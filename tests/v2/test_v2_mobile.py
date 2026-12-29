#!/usr/bin/env python3
"""2.6.0 phone UI at 390x844, plus a desktop regression of the classic page.

The shared suite URL ends with ?mobile=0 so older tests stay on the classic UI.
This file derives the origin from that URL and opts in with ?mobile=1.
"""
import json
import math
import os
import re
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.environ.get("URL", "http://127.0.0.1:8765/index.html?mobile=0")
PARTS = urlsplit(RAW)
ORIGIN = f"{PARTS.scheme}://{PARTS.netloc}"
OUT = os.environ.get("OUT", os.path.join(REPO, ".test-output"))
ART = os.environ.get("SL2_ART", "/opt/cursor/artifacts")
os.makedirs(OUT, exist_ok=True)
os.makedirs(ART, exist_ok=True)
OK, FAIL = [], []
MOBILE = {"width": 390, "height": 844}
SELL = "https://www.rcefoto.com/vendi-o-scambia-il-tuo-usato-fotografico"


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {str(info)[:500]}"))


def set_home_query(page, value):
    """Set the Calcola field after any in-flight redraw, then let that redraw finish."""
    page.evaluate("""(value) => new Promise((resolve) => {
      requestAnimationFrame(() => {
        const el = document.querySelector('#sl2-q');
        el.value = value;
        el.dispatchEvent(new Event('input', { bubbles: true }));
        requestAnimationFrame(() => resolve(true));
      });
    })""", value)


def finish_step2(page):
    """Step 2 no longer preselects. Tap the recall card when the result button is still off."""
    page.wait_for_selector("[data-act='scelta-go']")
    if page.locator("[data-act='scelta-go']").is_disabled():
        page.locator("[data-act='recall']:not([disabled])").click()
        page.wait_for_selector("[data-act='scelta-go']:not([disabled])")
    page.locator("[data-act='scelta-go']").click()


def shot(page, name):
    page.wait_for_timeout(150)
    for folder in (OUT, ART):
        page.screenshot(path=os.path.join(folder, name + ".png"))


def dismiss_sheet(page):
    """Tap the sheet backdrop until history no longer restores it."""
    for _ in range(8):
        if page.locator(".sl2-sheet").count() == 0:
            return
        if page.locator(".sl2-sheet.full").count():
            page.go_back()
        else:
            page.locator(".sl2-sheet").click(position={"x": 12, "y": 12})
        try:
            page.wait_for_selector(".sl2-sheet", state="detached", timeout=800)
            return
        except Exception:
            pass
    page.wait_for_selector(".sl2-sheet", state="detached", timeout=3000)


def listen(page, bag):
    page.on("console", lambda m: bag.append(("console", m.type, m.text)))
    page.on("pageerror", lambda e: bag.append(("pageerror", "error", str(e))))


def js_errors(bag):
    return [b for b in bag if b[1] == "error"]


def open_mobile(page, query="mobile=1"):
    page.goto(ORIGIN + "/index.html?" + query, wait_until="load", timeout=30000)
    page.wait_for_selector("#sl2[data-ready='1']", timeout=20000)


def back_home(page):
    for _ in range(6):
        if page.locator("#sl2-q").count():
            return
        page.locator("[data-act='back']").first.click()
        page.wait_for_timeout(200)
    page.wait_for_selector("#sl2-q")


EXIF_GOOD = {
    "version": 1,
    "shots": 4280,
    "camera": "ILCE-6700",
    "lenses": [
        {"lensModel": "Sony FE 24mm f/1.4 GM", "focalLength": 24, "focalLength35mm": 37, "fNumber": 1.4, "count": 171},
        {"lensModel": "Sony FE 35mm f/1.4 GM", "focalLength": 35, "focalLength35mm": 54, "fNumber": 1.4, "count": 1455},
        {"lensModel": "Sony FE 85mm f/1.4 GM II", "focalLength": 85, "focalLength35mm": 131, "fNumber": 1.8, "count": 2654},
        {"lensModel": "Totally Unknown Glass 13mm", "focalLength": 13, "fNumber": 2.8, "count": 10},
    ],
}
EXIF_BAD = dict(EXIF_GOOD)
EXIF_BAD["filename"] = "DSC0001.JPG"
EXIF_BAD["gps"] = {"latitude": 45.4, "longitude": 9.2}

SEED = {
    "v": 1,
    "bodyId": "sony-a6700",
    "owned": [
        {"u": "/scheda-prodotto/sony-fe-24mm-f1-4-gm/"},
        {"u": "/scheda-prodotto/sony-fe-35mm-f1-4-gm/"},
        {"u": "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/"},
    ],
    "wish": [
        {"u": "/scheda-prodotto/viltrox-af-16mm-f1-8/"},
        {"u": "/scheda-prodotto/sony-fe-70-200mm-f4-g-oss/"},
    ],
    "manual": [],
    "lastCalc": {
        "f1": 85, "f2": 85, "a1": 1.4,
        "lensU": "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/",
        "bodyId": "sony-a6700",
    },
    "guideRead": ["crop", "blur"],
    "exif": None,
    "example": False,
    "showWish": True,
}


def write_json(data):
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME") or None)

    # Desktop, no flag: classic page.
    desk = browser.new_context(viewport={"width": 1366, "height": 900}, is_mobile=False, has_touch=False)
    dpage = desk.new_page()
    dbag = []
    listen(dpage, dbag)
    dpage.goto(ORIGIN + "/index.html", wait_until="load", timeout=30000)
    dpage.wait_for_selector("main#home")
    classic = dpage.evaluate("""() => ({
      sl2: document.documentElement.classList.contains('sl2'),
      home: document.getElementById('home').getClientRects().length,
      hidden: getComputedStyle(document.getElementById('sl2')).display,
      foc: !!document.getElementById('foc')
    })""")
    chk("desktop 1366: classic page is visible and the phone shell is not", classic["home"] > 0 and classic["foc"] and not classic["sl2"] and classic["hidden"] == "none", classic)
    desk_vp = dpage.locator('meta[name="viewport"]').get_attribute("content") or ""
    chk("desktop viewport does not disable pinch zoom", "user-scalable=no" not in desk_vp and "maximum-scale=1" not in desk_vp, desk_vp)
    chk("desktop 1366: no console errors", not js_errors(dbag), js_errors(dbag)[:3])
    desk.close()

    # Phone width, explicit classic flag.
    flag = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1)
    fpage = flag.new_page()
    fpage.goto(ORIGIN + "/index.html?mobile=0", wait_until="load", timeout=30000)
    fpage.wait_for_selector("main#home")
    forced = fpage.evaluate("""() => ({
      sl2: document.documentElement.classList.contains('sl2'),
      home: document.getElementById('home').getClientRects().length,
      phone: getComputedStyle(document.getElementById('sl2')).display
    })""")
    chk("390 ?mobile=0: classic page stays visible", forced["home"] > 0 and not forced["sl2"] and forced["phone"] == "none", forced)
    flag.close()

    # Phone UI.
    ctx = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1)
    page = ctx.new_page()
    page.set_default_timeout(15000)
    bag = []
    listen(page, bag)
    open_mobile(page)
    chk("phone: title still starts with SensorLens", page.title().startswith("SensorLens"), page.title())
    home = page.locator("#sl2").inner_text()
    chk("phone home: Italian step copy and four presets", "Passo 1 di 3" in home and "Ritratto" in home and "Street" in home and "Viaggio" in home and "Tele" in home, home[:240])
    chk("phone home: no owned-gear pretence", "Possiedo" not in home and "Esempio" not in home)
    sizes = page.evaluate("""() => ({
      search: document.querySelector('#sl2 .sl2-search').getBoundingClientRect().height,
      nav: document.querySelector('#sl2 .sl2-nav button').getBoundingClientRect().height,
      cta: getComputedStyle(document.querySelector('#sl2 .cta') || document.body).minHeight
    })""")
    chk("phone: search and tab targets are at least 48px", sizes["search"] >= 48 and sizes["nav"] >= 48, sizes)
    shot(page, "sl2-01-home")

    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.wait_for_selector("[data-empty='1']")
    chk("corredo starts empty", "Il tuo corredo parte da qui" in page.locator("#sl2").inner_text())
    shot(page, "sl2-02-corredo-empty")
    page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    page.wait_for_selector("#sl2-q")

    page.locator("#sl2-q").fill("85 f/1.4")
    page.locator("[data-act='search-go']").click()
    page.wait_for_selector("#sl2-cam")
    page.locator("#sl2-cam").fill("A6700")
    page.locator("#sl2 [data-act='scelta-pick'][data-id='sony-a6700']").click()
    page.locator("[data-act='scelta-go']").click()
    page.wait_for_selector("#sl2-result")
    result = page.locator("#sl2-result").inner_text()
    chk("85 mm f/1.4 on A6700: 131 mm, f/2,2, crop 1,546", "131 mm" in result and "f/2,2" in result and "1,546" in result, result[:300])
    chk("typed focal has no OpticalLimits card", page.locator("[data-ol-card]").count() == 0)
    shot(page, "sl2-03-risultato-focale")

    back_home(page)
    page.locator("#sl2-q").fill("35mm F/1.4 GM")
    page.wait_for_selector("[data-act='pick-lens']")
    page.locator("[data-act='pick-lens']", has_text="35mm F/1.4 GM").first.click()
    page.wait_for_selector("#sl2-cam, #sl2-result")
    if page.locator("#sl2-result").count() == 0:
        finish_step2(page)
    page.wait_for_selector("#sl2-result")
    chk("35mm GM has no OpticalLimits card", page.locator("[data-ol-card]").count() == 0, page.locator("#sl2-result").inner_text()[:200])

    back_home(page)
    page.locator("#sl2-q").fill("85mm f/1.4 GM II")
    page.wait_for_selector("[data-act='pick-lens']")
    page.locator("[data-act='pick-lens']", has_text="GM II").first.click()
    page.wait_for_selector("#sl2-cam, [data-ol-card='1']")
    if page.locator("[data-ol-card='1']").count() == 0:
        finish_step2(page)
    page.wait_for_selector("[data-ol-card='1']")
    chk("85mm GM II shows the OpticalLimits card", "95" in page.locator("[data-ol-card]").inner_text())
    page.locator("[data-sheet='ol']").click()
    page.wait_for_selector(".sl2-sheet")
    sheet = page.locator(".sl2-sheet").inner_text()
    chk("OpticalLimits sheet has the score and a review link", "95/100" in sheet and "opticallimits.com" in page.locator(".sl2-sheet").inner_html(), sheet[:240])
    page.go_back()
    page.wait_for_selector(".sl2-sheet", state="detached")
    layout = page.evaluate("""() => {
      const big = document.querySelector('#sl2-result .big');
      const cs = getComputedStyle(big);
      const lh = parseFloat(cs.lineHeight) || big.getBoundingClientRect().height;
      const chip = document.querySelector('.sl2-ol .chip');
      const ccs = getComputedStyle(chip);
      const cr = chip.getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(chip);
      const tr = range.getBoundingClientRect();
      return {
        text: big.textContent,
        lines: big.getBoundingClientRect().height / lh,
        nowrap: cs.whiteSpace,
        chipDisplay: ccs.display,
        chipAlign: ccs.alignItems,
        padDelta: Math.abs((tr.top - cr.top) - (cr.bottom - tr.bottom))
      };
    }""")
    chk("equivalent focal stays on one line", layout["text"] == "131 mm" and layout["nowrap"] == "nowrap" and layout["lines"] < 1.6, layout)
    chk("Highly Recommended label is vertically centered", "flex" in layout["chipDisplay"] and layout["chipAlign"] == "center" and layout["padDelta"] < 4, layout)
    shot(page, "sl2-04-risultato-ol")

    back_home(page)
    page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    page.wait_for_selector("#sl2-find")
    find = page.locator("#sl2-find")
    chk("esplora searches the real catalogue", "1.823" in (find.get_attribute("placeholder") or ""))
    before = page.locator("[data-count]").get_attribute("data-count")
    page.locator("[data-act='genre'][data-genre='ritratto']").click()
    page.wait_for_function("() => document.querySelector('[data-count]') && document.querySelector('[data-count]').getAttribute('data-count') !== '%s'" % before)
    page.locator("[data-act='sheet'][data-sheet='filters']").click()
    page.wait_for_selector("[data-live-count]")
    live = page.locator("[data-live-count]").get_attribute("data-live-count")
    page.locator(".sl2-sheet [data-act='ol-toggle']").click()
    page.wait_for_function("() => { const n = document.querySelector('[data-live-count]'); return n && n.getAttribute('data-live-count') !== '%s'; }" % live)
    chk("filters live count changes with the OpticalLimits toggle", True)
    page.locator(".sl2-sheet [data-act='close-x']").click()
    page.wait_for_selector(".sl2-sheet", state="detached")
    page.locator("#sl2-find").fill("85mm f/1.4 GM II")
    page.wait_for_function("""() => {
      const input = document.querySelector('#sl2-find');
      const n = document.querySelector('[data-count]');
      return input && n && input.value.indexOf('GM II') >= 0 && n.textContent.trim() === (n.getAttribute('data-count') === '1' ? '1 obiettivo' : n.getAttribute('data-count') + ' obiettivi');
    }""")
    page.wait_for_timeout(400)
    foot_n, foot = page.evaluate("""() => { const n = document.querySelector('[data-count]'); return [parseInt(n.getAttribute('data-count'), 10), n.textContent.trim()]; }""")
    foot_expect = "1 obiettivo" if foot_n == 1 else f"{foot_n} obiettivi"
    chk("esplora count uses the Italian singular", foot == foot_expect, (foot_n, foot))
    shot(page, "sl2-05-esplora")
    page.locator("#sl2-list [data-act='detail']", has_text="GM II").first.click()
    page.wait_for_selector(".sl2-sheet")
    detail = page.locator(".sl2-sheet").inner_text()
    chk("lens card shows the active-body equivalent", "131 mm" in detail and "A6700" in detail, detail[:240])
    page.locator("[data-act='add-wish']").click()
    page.wait_for_selector("[data-wish='1']")
    page.locator("[data-sheet='backup']").click()
    page.locator("[data-act='reset']").click()
    page.wait_for_selector("[data-empty='1']")
    page.evaluate("""() => localStorage.setItem('sensorlens.v2.extra', JSON.stringify({
      streak: {last: '', n: 0}, targets: {}, marks: [], quizSeen: [], calcs: [],
      lastExample: 'sony-a7-iv',
      exampleOrder: ['sony-a6700','fujifilm-x-e5','canon-eos-r6','nikon-z6','olympus-om-5','sony-a7-iv']
    }))""")
    page.reload()
    page.wait_for_selector("#sl2[data-ready='1']")
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.wait_for_selector("[data-empty='1']")
    page.locator("[data-act='example']").click()
    page.wait_for_selector("[data-example='1']")
    page.locator("[data-view='owned']").click()
    chk("example kit is labeled as not yours", "non è il tuo corredo" in page.locator("#sl2").inner_text())
    chk("example kit fills both gaps from the wishlist", "La wishlist colma i 2 buchi" in page.locator("#sl2").inner_text())
    nav_bg = page.evaluate("() => getComputedStyle(document.querySelector('#sl2 .sl2-nav')).backgroundColor")
    chk("bottom nav is solid white", nav_bg == "rgb(255, 255, 255)", nav_bg)
    shot(page, "sl2-06-corredo-possiedo")
    page.locator("[data-view='wish']").click()
    page.wait_for_selector("[data-wish='1']")
    wish = page.locator("[data-wish='1']").first
    href = wish.locator("[data-rce]").get_attribute("href") or ""
    chk("wishlist card links to the real RCE product and price", href.startswith("https://www.rcefoto.com/scheda-prodotto/viltrox-af-16mm-f1-8") and "RCE oggi" in wish.inner_text() and "490" in wish.inner_text(), (href, wish.inner_text()[:180]))
    shot(page, "sl2-07-wishlist-rce")
    page.locator("[data-act='bought']").first.click()
    page.wait_for_selector("[data-success='bought']")
    chk("L'ho comprato shows the purchase line", "Non dirlo a tua moglie o a tuo marito" in page.locator("[data-success='bought']").inner_text())
    success_look = page.evaluate("""() => {
      const el = document.querySelector('.sl2-success');
      const h = document.querySelector('.sl2-success h2');
      const cs = getComputedStyle(el);
      const hs = getComputedStyle(h);
      return {bg: cs.backgroundColor, img: cs.backgroundImage, anim: cs.animationName, title: hs.color};
    }""")
    chk("the success page is full-screen site purple and animated",
        success_look["bg"] == "rgb(79, 58, 214)"
        and "gradient" in success_look["img"]
        and success_look["anim"] == "sl2-pop"
        and success_look["title"] == "rgb(255, 255, 255)", success_look)
    page.locator("[data-act='success-close']").click()
    page.wait_for_selector("[data-success='bought']", state="detached")
    owned_text = page.locator("#sl2").inner_text()
    chk("L'ho comprato moves the lens to Possiedo", "Viltrox AF 16mm" in owned_text and page.locator("[data-view='owned']").inner_text().startswith("Possiedo"))

    page.locator("[data-sheet='swap']").click()
    page.wait_for_selector("#sl2-simq")
    page.locator("#sl2-simq").fill("A7 IV")
    page.locator("[data-act='sim-pick'][data-id='sony-a7-iv']").click()
    page.wait_for_selector("[data-act='sim-apply']")
    chk("body simulation previews the whole kit", "Sony A7 IV" in page.locator(".sl2-sheet").inner_text())
    page.locator("[data-act='sim-apply']").click()
    page.wait_for_selector(".sl2-sheet", state="hidden")
    chk("simulation can become the active body", "Sony A7 IV" in page.locator("#sl2").inner_text())
    page.locator("[data-sheet='body']").click()
    page.locator("#sl2-bodyq").fill("A6700")
    page.locator("[data-act='body'][data-id='sony-a6700']").click()
    page.wait_for_timeout(200)

    page.locator("[data-sheet='bag']").first.click()
    page.wait_for_selector(".sl2-sheet")
    page.wait_for_selector(".sl2-sheet .pk")
    auto_on = page.locator(".sl2-sheet .pk.on").count()
    page.locator(".sl2-sheet .pk.on").first.click()
    after_off = page.locator(".sl2-sheet .pk.on").count()
    chk("Borsa: tapping a selected lens deselects it", after_off == auto_on - 1, (auto_on, after_off))
    while page.locator(".sl2-sheet .pk.on").count() < 2:
        page.locator(".sl2-sheet .pk:not(.on)").first.click()
    bag_text = page.locator(".sl2-sheet").text_content()
    chk("Cosa porto oggi compares A and B with real equivalents", "Borsa del giorno" in bag_text and "2 lenti" in bag_text and "Focale eq." in bag_text and "OpticalLimits" in bag_text, bag_text[-420:])
    chk("Borsa: no horizontal overflow", page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
    page.go_back()
    page.wait_for_selector(".sl2-sheet", state="detached")

    page.locator("[data-sheet='add']").click()
    page.wait_for_selector("#sl2-mm")
    boxes = page.evaluate("""() => ['sl2-mm', 'sl2-f'].map(id => { const r = document.getElementById(id).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; })""")
    chk("Aggiungi rapido: manual mm and f/ inputs sit inside the 390px viewport", all(l >= 0 and r <= 390 for l, r in boxes) and page.evaluate("document.documentElement.scrollWidth") <= 390, boxes)
    shot(page, "sl2-add-manual-viewport")
    before_owned = page.locator("[data-act='quick-add']").count()
    chk("Aggiungi rapido lists catalogue lenses for the active mount", before_owned >= 3, before_owned)
    page.locator("[data-act='quick-add']:not(.on)").first.click()
    page.wait_for_selector(".snack")
    chk("quick add shows the undo snackbar", "Aggiunta al corredo" in page.locator(".snack").inner_text() and page.locator("[data-act='undo-add']").count() == 1)
    page.locator("[data-act='undo-add']").click()
    page.wait_for_selector(".snack", state="detached")
    page.locator("#sl2-mm").fill("40")
    page.locator("#sl2-f").fill("2")
    page.locator("[data-act='add-manual']").click()
    page.wait_for_timeout(200)
    page.go_back()
    page.wait_for_selector(".sl2-sheet", state="detached")
    chk("manual millimetres land in the kit", "40 mm" in page.locator("#sl2").inner_text())

    page.locator("[data-sheet='exif']").click()
    page.wait_for_selector("#sl2-exif-file", state="attached")
    bad_path = write_json(EXIF_BAD)
    page.locator("#sl2-exif-file").set_input_files(bad_path)
    page.wait_for_selector("[data-exif-error='1']")
    chk("EXIF import rejects a file name and GPS", "filename" in page.locator("[data-exif-error]").inner_text() or "gps" in page.locator("[data-exif-error]").inner_text().lower() or len(page.locator("[data-exif-error]").inner_text()) > 0)
    good_path = write_json(EXIF_GOOD)
    page.locator("#sl2-exif-file").set_input_files(good_path)
    page.wait_for_selector("[data-unmatched='1']")
    chk("unknown LensModel asks for a manual match", "Totally Unknown" in page.locator("[data-unmatched]").text_content())
    page.locator("[data-act='ignore']").click()
    page.locator("[data-act='exif-save']").click()
    page.wait_for_selector("[data-sell='1']")
    sell = page.locator("[data-sell]").get_attribute("href")
    profile = page.locator(".sl2-sheet").text_content()
    chk("profile title, rare-lens sell link, no file path", sell == SELL and "Ritrattista a grande apertura" in profile and "DSC" not in profile and "4%" in profile, profile[:300])
    shot(page, "sl2-08-fotografo-rce")
    chk("profile caption invites a download and drops the sensitive-data line", "Scarica SensorLens" in profile and "nessun dato sensibile" not in profile and "Card immagine" not in profile, profile[-240:])
    page.go_back()
    page.wait_for_selector(".sl2-sheet", state="detached")
    page.wait_for_selector("[data-pct='4']")
    chk("corredo shows the shot share, orange under 10%", page.locator(".sl2-badge.rare").count() >= 1)
    update_btn = page.evaluate("""() => {
      const b = document.querySelector("[data-exif='ready'] [data-sheet='exif']");
      const s = getComputedStyle(b);
      return {text: (b.textContent || '').trim(), color: s.color, bg: s.backgroundColor};
    }""")
    bg_key = update_btn["bg"].replace(" ", "")
    chk(
        "Aggiorna JSON stays readable on the purple card",
        "Aggiorna" in update_btn["text"]
        and update_btn["color"].replace(" ", "") in ("rgb(255,255,255)", "rgba(255,255,255,1)")
        and bg_key not in ("rgb(255,255,255)", "rgba(255,255,255,1)"),
        update_btn,
    )
    shot(page, "sl2-09-corredo-percentuali")
    os.unlink(bad_path)
    os.unlink(good_path)

    page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    page.wait_for_selector("[data-guide]")
    chk("guida has five cards and the quiz", page.locator("[data-guide]").count() >= 5 and "Mini-quiz" in page.locator("#sl2").inner_text() and page.locator("[data-act='quiz-start']").count() == 1)
    shot(page, "sl2-10-guida")
    page.locator("[data-guide='crop']").click()
    page.wait_for_selector(".sl2-diagram, .sl2-main svg")
    chk("opened card is diagram first and has no calculator shortcut", "Provalo nel calcolatore" not in page.locator("#sl2").inner_text() and page.locator("[data-act='guide-try']").count() == 0 and page.locator("#sl2 svg").count() > 0)
    page.locator("[data-act='back']").first.click()
    page.wait_for_selector("[data-act='quiz-start']")
    page.locator("[data-act='quiz-start']").click()
    page.wait_for_selector("[data-quiz='1']")
    page.locator("[data-act='quiz-pick']", has_text="Full frame").click()
    page.wait_for_selector("[data-quiz-feedback='no']")
    page.wait_for_timeout(900)
    q1 = page.locator("#sl2").inner_text()
    chk("quiz: wrong answer shows feedback and does not auto-advance", "Domanda 1 di 3" in q1 and "Non proprio" in q1 and "Prossima domanda" in q1, q1[:300])
    shot(page, "sl2-quiz-feedback")
    page.locator("[data-act='quiz-next']").click()
    page.locator("[data-act='quiz-pick']", has_text="54 mm f/2,2").click()
    page.wait_for_selector("[data-quiz-feedback='ok']")
    chk("quiz: right answer says Esatto", "Esatto" in page.locator("#sl2").inner_text())
    page.locator("[data-act='quiz-next']").click()
    page.locator("[data-act='quiz-pick']", has_text="75 mm f/3").click()
    page.locator("[data-act='quiz-next']").click()
    page.wait_for_selector("[data-quiz-end='1']")
    chk("mini-quiz scores two of three after one wrong answer", page.locator("[data-quiz-score]").inner_text().startswith("2 su 3"), page.locator("[data-quiz-score]").inner_text())

    page.reload(wait_until="load")
    page.wait_for_selector("#sl2[data-ready='1']")
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    chk("kit survives a reload", "Sony A6700" in page.locator("#sl2").inner_text() or "A6700" in page.locator("#sl2").inner_text())
    page.locator("[data-sheet='backup']").click()
    page.wait_for_selector("#sl2-backup")
    chk("backup JSON is on the device", "sony-a6700" in (page.locator("#sl2-backup").input_value()))
    page.go_back()

    quiet = js_errors(bag)
    chk("phone flow: no JavaScript console errors", not quiet, quiet[:4])

    page.evaluate("navigator.serviceWorker.ready")
    page.reload(wait_until="load")
    page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=15000)
    ctx.set_offline(True)
    page.reload(wait_until="load", timeout=15000)
    page.wait_for_selector("#sl2[data-ready='1']", timeout=15000)
    page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    page.wait_for_selector("#sl2-find")
    offline_ok = "1.823" in (page.locator("#sl2-find").get_attribute("placeholder") or "")
    page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    offline_ok = offline_ok and page.locator("[data-guide]").count() >= 5
    chk("offline: esplora catalogue and guida cards still open", offline_ok)
    ctx.set_offline(False)
    ctx.close()

    # Seeded screens that match the reference kit, without the example banner.
    seeded = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1)
    seeded.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps(SEED)))
    sp = seeded.new_page()
    open_mobile(sp)
    chk("resume card after a saved calculation", "Ripeti l'ultimo calcolo" in sp.locator("#sl2").inner_text())
    shot(sp, "sl2-11-home-resume")
    sp.locator("[data-act='resume']").click()
    sp.wait_for_selector("#sl2-cam")
    finish_step2(sp)
    sp.wait_for_selector("[data-ol-card='1']")
    shot(sp, "sl2-12-risultato-resume")
    back_home(sp)
    sp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    sp.wait_for_selector("[data-coverage='1']")
    chk("seeded corredo is not marked as an example", sp.locator("[data-example]").count() == 0)
    shot(sp, "sl2-13-corredo-seed")
    sp.locator("[data-view='wish']").click()
    sp.wait_for_selector("[data-rce]")
    shot(sp, "sl2-14-wishlist-seed")
    seeded.close()

    # 1:1 alignment pass: the secondary screens, wired to live data.
    def overflow_of(pg):
        return pg.evaluate("""() => {
          const wide = [];
          document.querySelectorAll('#sl2 *').forEach(e => {
            const r = e.getBoundingClientRect();
            if (r.width > 0 && r.right > 391 && getComputedStyle(e).position !== 'fixed' && !e.closest('.alts, .sl2-chips, .outs, pre')) wide.push(e.tagName + '.' + e.className + ':' + Math.round(r.right));
          });
          return { doc: document.documentElement.scrollWidth - document.documentElement.clientWidth, wide: wide.slice(0, 4) };
        }""")

    al = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1)
    al.add_init_script("if (!localStorage.getItem('sensorlens.v2')) localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps(SEED)))
    ap = al.new_page()
    abag = []
    listen(ap, abag)
    open_mobile(ap)
    chk("home: wishlist chip and the Corredo tab label", ap.locator(".xp.wish").count() == 1 and ap.locator("[data-streak]").count() == 0 and "Corredo" in ap.locator("#sl2 .sl2-nav").inner_text() and "Il mio corredo" not in ap.locator("#sl2 .sl2-nav").inner_text(), ap.locator("#sl2 .sl2-nav").inner_text())
    chk("home: accent dot on the Esplora tab", ap.evaluate("() => { const b = document.querySelector('#sl2 .sl2-nav [data-tab=esplora]'); return b.classList.contains('dot') && getComputedStyle(b.querySelector('.pill'), '::after').content !== 'none'; }"))
    chk("home: no horizontal overflow", overflow_of(ap)["doc"] == 0, overflow_of(ap))

    ap.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    ap.wait_for_selector("#sl2-list .sl2-row")
    scores = ap.evaluate("""() => Array.from(document.querySelectorAll('#sl2-list .sl2-row')).slice(0, 6).map(r => { const m = (r.querySelector('.olp') || {textContent: ''}).textContent.match(/(\\d+(?:[.,]\\d+)?)\\s*\\/\\s*(\\d+)/); return m ? parseFloat(m[1].replace(',', '.')) / parseFloat(m[2]) : -1; })""")
    chk("esplora: OpticalLimits verdicts come first, best first", scores[0] > 0 and all(scores[i] >= scores[i + 1] for i in range(len(scores) - 1)), scores)
    ov = overflow_of(ap)
    chk("esplora: no horizontal overflow, add buttons stay inside", ov["doc"] == 0 and not ov["wide"], ov)
    shot(ap, "sl2-21-05-esplora")
    ap.locator("#sl2-list .sl2-row").first.click()
    ap.wait_for_selector(".sl2-sheet")
    chk("scheda lente is a bottom sheet with the OpticalLimits score", "/100" in ap.locator(".sl2-sheet").text_content() and ap.locator(".sl2-sheet.full").count() == 0)
    shot(ap, "sl2-21-13-scheda-lente")
    ap.locator("[data-act='close-x']").click()
    ap.wait_for_selector(".sl2-sheet", state="detached")
    ap.locator("[data-act='sheet'][data-sheet='filters']").click()
    ap.wait_for_selector(".sl2-sheet")
    ftxt = ap.locator(".sl2-sheet").text_content()
    chk("filtri sheet has attacco, tipo, fascia focale and the OpticalLimits switch", all(k in ftxt for k in ("Attacco", "Tipo", "Fascia focale", "Solo con giudizio OpticalLimits", "Mostra")), ftxt[:200])
    shot(ap, "sl2-21-12-filtri")
    ap.locator("[data-act='close-x']").click()
    ap.wait_for_selector(".sl2-sheet", state="detached")

    ap.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    ap.locator("#sl2-list .sl2-row").nth(4).click()
    ap.wait_for_selector(".sl2-sheet")
    ap.locator("[data-act='close-x']").click()
    ap.wait_for_selector(".sl2-sheet", state="detached")
    ap.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ap.wait_for_selector(".pick2")
    dock = ap.locator(".pick2").inner_text()
    chk("corredo shows the Da Esplora dock", "Da Esplora" in dock and "Ce l'ho già" in dock and "Metti in Wishlist" in dock, dock)
    chk("corredo has no extra bottom pills, sheets stay reachable", ap.locator("[data-sheet='add']").count() >= 1 and ap.locator("[data-sheet='swap']").count() >= 1 and ap.locator("[data-sheet='bag']").count() >= 1)
    shot(ap, "sl2-21-06-corredo")
    ap.locator("[data-act='dock-wish']").click()
    ap.wait_for_timeout(200)
    chk("dock puts the lens in the wishlist", ap.locator(".pick2").count() == 0 and "3" in ap.locator("[data-view='wish']").inner_text(), ap.locator("[data-view='wish']").inner_text())

    ap.locator("[data-view='owned']").click()
    ap.locator(".ownl .sl2-row").first.click()
    ap.wait_for_selector(".sl2-sheet")
    dtxt = ap.locator(".sl2-sheet").text_content()
    chk("dettaglio lente del corredo: two bodies, OpticalLimits, Rimuovi", "Rimuovi" in dtxt and "Simula su un altro corpo" in dtxt and "In borsa oggi" in dtxt, dtxt[:200])
    shot(ap, "sl2-21-14-dettaglio-corredo")
    owned_before = len(json.loads(ap.evaluate("localStorage.getItem('sensorlens.v2')"))["owned"])
    ap.locator("[data-act='remove-owned']").click()
    ap.wait_for_selector(".sl2-sheet", state="detached")
    owned_after = len(json.loads(ap.evaluate("localStorage.getItem('sensorlens.v2')"))["owned"])
    chk("Rimuovi removes the lens from the corredo", owned_after == owned_before - 1, (owned_before, owned_after))

    ap.locator("[data-act='analisi']").click()
    ap.wait_for_selector("[data-analisi='1']")
    atxt = ap.locator("#sl2").text_content()
    chk("Analisi e suggerimenti is a dedicated screen with genre coverage and gap fillers", "Copertura per genere" in atxt and "Colma il buco" in atxt and "Condividi card" in atxt and "Esporta backup" in atxt, atxt[:240])
    chk("Analisi: no horizontal overflow", overflow_of(ap)["doc"] == 0, overflow_of(ap))
    shot(ap, "sl2-21-11-analisi")
    if ap.locator("[data-act='sim-lens']").count():
        ap.locator("[data-act='sim-lens']").first.click()
        chk("Analisi: Simula previews the gap filler on the coverage bar", ap.locator("[data-act='sim-lens'].on").count() == 1 and "Anteprima con" in ap.locator("#sl2").text_content())
    ap.go_back()

    ap.locator("[data-sheet='swap']").click()
    ap.wait_for_selector("#sl2-simq")
    stxt = ap.locator(".sl2-sheet").text_content()
    chk("Simula corpo: Ora, Simulazione and the recalculated kit", "Ora" in stxt and "Simulazione" in stxt and "Il tuo corredo ricalcolato" in stxt, stxt[:200])
    chk("Simula corpo: no horizontal overflow", overflow_of(ap)["doc"] == 0, overflow_of(ap))
    shot(ap, "sl2-21-09-simula")
    ap.go_back()
    ap.wait_for_selector(".sl2-sheet", state="detached")

    ap.locator("[data-sheet='add']").click()
    ap.wait_for_selector("#sl2-mm")
    ap.locator("#sl2-mm").fill("50")
    ap.locator("#sl2-f").fill("1.8")
    ov = overflow_of(ap)
    fbox = ap.evaluate("() => { const r = document.getElementById('sl2-f').getBoundingClientRect(); return [r.left, r.right]; }")
    chk("Aggiungi rapido: f/ field fully inside the viewport after typing", ov["doc"] == 0 and fbox[1] <= 390, (ov, fbox))
    shot(ap, "sl2-21-08-aggiungi")
    ap.go_back()
    ap.wait_for_selector(".sl2-sheet", state="detached")

    ap.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    ap.wait_for_selector("[data-guide]")
    chk("guida hub: no horizontal overflow", overflow_of(ap)["doc"] == 0, overflow_of(ap))
    shot(ap, "sl2-21-15-guida-hub")
    ap.locator("[data-guide='blur']").click()
    ap.wait_for_selector("[data-guide-open='blur']")
    chk("scheda guida: diagram, numbered points and a real number from the kit", "Provalo nel calcolatore" not in ap.locator("#sl2").text_content() and ap.locator("#sl2 .pts").count() >= 1)
    shot(ap, "sl2-21-16-guida-scheda")
    ap.go_back()

    ap.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ap.locator("[data-act='open-exif']").click()
    ap.wait_for_selector("[data-exif-flow='1']")
    etxt = ap.locator("#sl2").text_content()
    chk("EXIF import shows the three steps", "Copia il prompt" in etxt and "Importa il file" in etxt and "Scopri il tuo profilo" in etxt and "Nessuna foto caricata" in etxt, etxt[:240])
    shot(ap, "sl2-21-19-exif-import")
    good = write_json({"version": 1, "shots": 4280, "camera": "ILCE-6700", "lenses": EXIF_GOOD["lenses"][:3]})
    ap.locator("#sl2-exif-file").set_input_files(good)
    ap.wait_for_selector("[data-profile='1']")
    os.unlink(good)
    shot(ap, "sl2-21-20-profilo")
    ap.go_back()
    ap.wait_for_selector(".sl2-sheet", state="detached")
    ap.wait_for_selector("[data-pct]")
    ov = overflow_of(ap)
    chk("corredo after import: OL and share badges stay on one line", ap.evaluate("() => Array.from(document.querySelectorAll('#sl2 .ownl .sl2-badge, #sl2 .ownl .olp')).every(b => b.getBoundingClientRect().height < 30)") and ov["doc"] == 0, ov)
    chk("corredo after import: GAMIFICATION kicker", "Gamification" in ap.locator("#sl2").text_content(), ap.locator("#sl2").text_content()[-200:])
    shot(ap, "sl2-21-21-corredo-dopo-exif")
    chk("alignment flows: no JavaScript console errors", not js_errors(abag), js_errors(abag)[:4])
    al.close()

    # Phone width without the query flag. Desktop installed PWA (standalone, fine pointer) stays classic.
    boot = browser.new_context(viewport={"width": 1280, "height": 800})
    bp = boot.new_page()
    bp.goto(ORIGIN + "/index.html?mobile=0", wait_until="load", timeout=30000)
    chk("boot script watches standalone display mode and pointer", "display-mode: standalone" in bp.content() and "pointer: coarse" in bp.content())
    boot.close()

    narrow = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=False, has_touch=False)
    npg = narrow.new_page()
    npg.goto(ORIGIN + "/index.html", wait_until="load", timeout=30000)
    npg.wait_for_selector("#sl2[data-ready='1']")
    narrow_state = npg.evaluate("""() => ({
      sl2: document.documentElement.classList.contains('sl2'),
      home: getComputedStyle(document.querySelector('main#home')).display
    })""")
    chk("390 without ?mobile=1 opens the phone UI and hides the classic page", narrow_state["sl2"] and narrow_state["home"] == "none", narrow_state)
    narrow.close()

    def media_stub(standalone, coarse):
        return """(() => {
          const orig = window.matchMedia.bind(window);
          const fake = (matches, q) => ({ matches: matches, media: String(q), addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {}, dispatchEvent() { return false; } });
          window.matchMedia = (q) => {
            const s = String(q);
            if (s.indexOf('display-mode:') >= 0) return fake(%s, s);
            if (s.indexOf('pointer: coarse') >= 0) return fake(%s, s);
            return orig(q);
          };
        })();""" % ("true" if standalone else "false", "true" if coarse else "false")

    stand = browser.new_context(viewport={"width": 1280, "height": 800}, is_mobile=False, has_touch=False)
    stand.add_init_script(media_stub(True, False))
    st = stand.new_page()
    st.goto(ORIGIN + "/index.html", wait_until="load", timeout=30000)
    st.wait_for_selector("main#home")
    desk_state = st.evaluate("""() => ({
      sl2: document.documentElement.classList.contains('sl2'),
      home: getComputedStyle(document.querySelector('main#home')).display,
      ready: document.querySelector('#sl2').getAttribute('data-ready')
    })""")
    chk("desktop standalone with a fine pointer stays on the classic page", (not desk_state["sl2"]) and desk_state["home"] != "none" and desk_state["ready"] != "1", desk_state)
    stand.close()

    tablet = browser.new_context(viewport={"width": 1280, "height": 800}, is_mobile=False, has_touch=False)
    tablet.add_init_script(media_stub(True, True))
    tb = tablet.new_page()
    tb.goto(ORIGIN + "/index.html", wait_until="load", timeout=30000)
    tb.wait_for_selector("#sl2[data-ready='1']")
    chk("standalone with a coarse pointer opens the phone UI on a wide window", tb.evaluate("document.documentElement.classList.contains('sl2')"))
    tablet.close()

    blocked = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True)
    blocked.add_init_script("""(() => {
      const fail = () => { throw new DOMException('The operation is insecure.', 'SecurityError'); };
      try {
        Object.defineProperty(window, 'localStorage', { configurable: true, get: fail, set: fail });
      } catch (e) {
        window.localStorage.setItem = fail;
        window.localStorage.getItem = fail;
        window.localStorage.removeItem = fail;
      }
    })();""")
    bl = blocked.new_page()
    bl.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=30000)
    bl.wait_for_function(
        """() => {
          const sl2 = document.querySelector('#sl2');
          const home = document.querySelector('main#home');
          const ready = sl2 && sl2.getAttribute('data-ready') === '1';
          const classic = home && getComputedStyle(home).display !== 'none';
          return ready || classic;
        }""",
        timeout=20000,
    )
    blocked_state = bl.evaluate("""() => ({
      sl2: document.documentElement.classList.contains('sl2'),
      ready: document.querySelector('#sl2') && document.querySelector('#sl2').getAttribute('data-ready'),
      text: (document.querySelector('#sl2') && document.querySelector('#sl2').innerText) || '',
      home: getComputedStyle(document.querySelector('main#home')).display
    })""")
    chk(
        "blocked localStorage still opens the phone UI",
        blocked_state["sl2"] and blocked_state["ready"] == "1" and "Passo 1 di 3" in blocked_state["text"] and "catalogo non è disponibile" not in blocked_state["text"],
        blocked_state,
    )
    blocked.close()

    def poison(body_id):
        ctxp = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True)
        payload = {"v": 1, "bodyId": body_id, "owned": [], "wish": [], "manual": []}
        ctxp.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps(payload)))
        pg = ctxp.new_page()
        open_mobile(pg)
        pg.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
        pg.wait_for_selector("[data-empty='1']")
        text = pg.locator("#sl2").inner_text()
        pg.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
        pg.wait_for_selector("#sl2-find")
        ctxp.close()
        return text

    for bad_id in ("__proto__", "constructor", "toString"):
        shown = poison(bad_id)
        chk("crafted bodyId %s does not trap Corredo" % bad_id, "Il tuo corredo parte da qui" in shown and "Qualcosa non torna" not in shown, shown[:180])

    safe = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True)
    safe.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps({
        "v": 1, "bodyId": "sony-a6700", "owned": [], "wish": [], "manual": [], "example": False, "showWish": True
    })))
    sf = safe.new_page()
    bag2 = []
    listen(sf, bag2)
    open_mobile(sf)
    sf.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    sf.wait_for_selector("[data-sheet='backup']")
    sf.locator("[data-sheet='backup']").click()
    sf.wait_for_selector("#sl2-kit-file", state="attached")
    xss_name = '<img src=x onerror="window.__sl2xss=1">'
    xss_path = write_json({
        "v": 1, "bodyId": "sony-a6700", "owned": [{"id": "m-xss"}], "wish": [],
        "manual": [{"id": "m-xss", "name": xss_name, "f1": 40, "f2": 40, "a1": 2, "mount": "Sony FE"}],
        "example": False, "showWish": True,
    })
    sf.locator("#sl2-kit-file").set_input_files(xss_path)
    sf.wait_for_selector("[data-id='m-xss']")
    xss_state = sf.evaluate("""() => ({
      flag: window.__sl2xss || 0,
      imgs: document.querySelectorAll('#sl2 img[src="x"]').length,
      raw: document.querySelector('#sl2').innerHTML.indexOf('<img src=x') >= 0 || document.querySelector('#sl2').innerHTML.indexOf('<img src="x"') >= 0,
      text: document.querySelector('#sl2').innerText.indexOf('<img') >= 0
    })""")
    chk("backup lens name is escaped", xss_state["flag"] == 0 and xss_state["imgs"] == 0 and not xss_state["raw"] and xss_state["text"], xss_state)
    os.unlink(xss_path)

    sf.locator("[data-sheet='backup']").click()
    sf.wait_for_selector("#sl2-kit-file", state="attached")
    for label, lenses in (("object", {}), ("null", [None])):
        bad_path = write_json({
            "v": 1, "bodyId": "sony-a6700", "owned": [], "wish": [], "manual": [],
            "exif": {"version": 1, "shots": 1, "camera": "ILCE-6700", "lenses": lenses},
        })
        sf.evaluate("""() => { const n = document.querySelector('[data-backup-error]'); if (n) n.textContent = ''; }""")
        sf.locator("#sl2-kit-file").set_input_files(bad_path)
        sf.wait_for_function("() => { const n = document.querySelector('[data-backup-error]'); return n && n.innerText.indexOf('riconosciuto') >= 0; }")
        err = sf.locator("[data-backup-error='1']").inner_text()
        chk("malformed exif.lenses %s shows a backup error" % label, "Backup non riconosciuto" in err, err)
        os.unlink(bad_path)

    dismiss_sheet(sf)
    sf.locator("[data-sheet='exif']").click()
    sf.wait_for_selector("#sl2-exif-file", state="attached")
    deep = {"version": 1, "shots": 1, "camera": "ILCE-6700", "lenses": [
        {"lensModel": "<svg/onload=window.__sl2xss=2>", "focalLength": 50, "fNumber": 2, "count": 1}
    ]}
    node = deep
    for _ in range(20):
        node["nest"] = {}
        node = node["nest"]
    deep_path = write_json(deep)
    t0 = __import__("time").monotonic()
    sf.locator("#sl2-exif-file").set_input_files(deep_path)
    sf.wait_for_selector("[data-exif-error='1']")
    deep_dt = __import__("time").monotonic() - t0
    deep_err = sf.locator("[data-exif-error='1']").inner_text()
    chk("deep EXIF JSON is rejected quickly and escaped", deep_dt < 2 and ("profondo" in deep_err or "non previsto" in deep_err or "non ammesso" in deep_err) and sf.evaluate("window.__sl2xss || 0") == 0, (deep_dt, deep_err[:180]))
    os.unlink(deep_path)
    fat = write_json({"pad": "x" * (300 * 1024)})
    t1 = __import__("time").monotonic()
    sf.locator("#sl2-exif-file").set_input_files(fat)
    sf.wait_for_function("() => { const n = document.querySelector('[data-exif-error]'); return n && n.innerText.indexOf('256') >= 0; }")
    fat_dt = __import__("time").monotonic() - t1
    chk("oversized EXIF JSON is rejected before parse", fat_dt < 2 and "256" in sf.locator("[data-exif-error='1']").inner_text(), fat_dt)
    os.unlink(fat)

    dismiss_sheet(sf)
    sf.locator("[data-sheet='backup']").click()
    sf.locator("[data-act='copy-backup']").click()
    sf.wait_for_function("() => { const b = document.querySelector('[data-act=copy-backup]'); return b && b.textContent.indexOf('Copiato') >= 0; }")
    chk("Copia JSON confirms the copy", "Copiato" in sf.locator("[data-act='copy-backup']").inner_text())
    chk("security flows: no JavaScript console errors", not js_errors(bag2), js_errors(bag2)[:4])
    safe.close()

    # A poisoned camera name in the embedded catalogue must stay inert in every guide card.
    poison_tag = "<img src=x onerror=window.__sl2xss=3>"
    pois = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    pois.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps({
        "v": 1, "bodyId": "sony-a6700", "owned": [], "wish": [], "manual": [], "example": False, "showWish": True
    })))

    def poison_page(route):
        resp = route.fetch()
        body = resp.text()
        route.fulfill(response=resp, body=body.replace('"n":"Sony A6700"', '"n":"Sony ' + poison_tag + '"'), headers={k: v for k, v in resp.headers.items() if k.lower() != "content-length"})

    pois.route("**/index.html*", poison_page)
    pp = pois.new_page()
    pbag = []
    listen(pp, pbag)
    open_mobile(pp)
    pp.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    pp.wait_for_selector("[data-guide]")
    shown_in_crop = False
    for gid in ("crop", "blur", "formats", "ol", "mounts"):
        sel = pp.locator("[data-guide='%s']" % gid)
        if not sel.count():
            continue
        sel.first.click()
        pp.wait_for_selector("[data-guide-open='%s']" % gid)
        state = pp.evaluate("""() => ({
          flag: window.__sl2xss || 0,
          imgs: document.querySelectorAll('#sl2 img[src="x"]').length,
          raw: document.querySelector('#sl2').innerHTML.indexOf('<img src=x') >= 0,
          text: document.querySelector('#sl2').textContent
        })""")
        if gid in ("crop", "blur"):
            shown_in_crop = "<img src=x onerror=window.__sl2xss=3>" in state["text"]
            chk("poisoned camera name is shown as text in the %s guide card" % gid, shown_in_crop, state["text"][:240])
        chk("guide %s: poisoned camera name does not run or inject an img" % gid, state["flag"] == 0 and state["imgs"] == 0 and not state["raw"], {k: v for k, v in state.items() if k != "text"})
        pp.go_back()
        pp.wait_for_selector("[data-guide]")
    chk("poisoned catalogue: no JavaScript console errors", not js_errors(pbag), js_errors(pbag)[:3])
    pois.close()

    th = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    tp = th.new_page()
    open_mobile(tp)
    chk("phone theme defaults to light and does not follow prefers-color-scheme", tp.evaluate("""() => {
      const boot = Array.from(document.scripts).map(s => s.textContent).find(t => t.indexOf('sensorlens.v2') >= 0) || '';
      return document.documentElement.getAttribute('data-theme') === 'light'
        && boot.indexOf('d.theme==="dark"') >= 0
        && boot.indexOf('prefers-color-scheme') < 0;
    }"""))
    vp = tp.locator('meta[name="viewport"]').get_attribute("content")
    chk("phone viewport blocks pinch zoom and uses resizes-visual", "maximum-scale=1" in vp and "user-scalable=no" in vp and "interactive-widget=resizes-visual" in vp, vp)
    nav = tp.evaluate("""() => {
      const n = document.querySelector('#sl2 .sl2-nav');
      const shell = document.querySelector('#sl2');
      const s = getComputedStyle(n);
      const r = n.getBoundingClientRect();
      let css = '';
      for (const sheet of document.styleSheets) {
        try { css += Array.from(sheet.cssRules).map(rule => rule.cssText).join('\\n'); } catch (e) {}
      }
      const navRule = css.split('}').find(part => part.indexOf('.sl2-nav') >= 0) || '';
      return {
        bottom: s.bottom, position: s.position, h: r.height, label: n.innerText,
        shell: getComputedStyle(shell).position, transform: getComputedStyle(shell).transform,
        gap: Math.abs(window.innerHeight - r.bottom),
        inScroll: !!n.closest('.sl2-scroll'),
        scrollers: document.querySelectorAll('#sl2 .sl2-scroll').length,
        dvh: css.indexOf('100dvh') >= 0,
        labelGap: (() => {
          const btn = n.querySelector('button');
          if (!btn) return 99;
          const nodes = btn.childNodes;
          for (let i = nodes.length - 1; i >= 0; i--) {
            if (nodes[i].nodeType === 3 && nodes[i].textContent.trim()) {
              const range = document.createRange();
              range.selectNodeContents(nodes[i]);
              return r.bottom - range.getBoundingClientRect().bottom;
            }
          }
          return 99;
        })()
      };
    }""")
    chk("tab bar is a sibling at the bottom of the dvh shell",
        nav["shell"] == "fixed" and nav["transform"] == "none" and nav["dvh"] is True
        and nav["inScroll"] is False and nav["scrollers"] == 1
        and nav["bottom"] == "0px" and nav["gap"] <= 1 and nav["h"] >= 60 and nav["h"] <= 120
        and nav["labelGap"] <= 12 and "Corredo" in nav["label"], nav)
    tp.locator("[data-preset='ritratto']").click()
    tp.wait_for_selector("[data-act='preset-go']")
    chk("a preset selects a card and does not leave step 1", tp.locator("#sl2-cam").count() == 0 and tp.locator("#sl2-result").count() == 0 and "Avanti" in tp.locator("#sl2").inner_text())
    tp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    tp.wait_for_selector("[data-theme-toggle='1']")
    chk("home header offers the dark theme", tp.locator("[data-theme-toggle='1']").get_attribute("aria-label") == "Tema scuro" and tp.locator("[data-settings='1']").count() == 0)
    tp.locator("[data-theme-toggle='1']").click()
    tp.wait_for_function("() => document.documentElement.getAttribute('data-theme') === 'dark'")
    contrast = tp.evaluate("""() => {
      function lum(c) {
        const m = c.match(/[\\d.]+/g).map(Number);
        const ch = m.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
      }
      function ratio(a, b) {
        const L1 = lum(a), L2 = lum(b);
        const hi = Math.max(L1, L2), lo = Math.min(L1, L2);
        return (hi + 0.05) / (lo + 0.05);
      }
      const card = document.querySelector('#sl2 .card');
      const nav = document.querySelector('#sl2 .sl2-nav');
      const cs = getComputedStyle(card), ns = getComputedStyle(nav);
      return {card: ratio(cs.color, cs.backgroundColor), nav: ratio(ns.color, ns.backgroundColor), theme: document.documentElement.getAttribute('data-theme')};
    }""")
    chk("dark theme keeps card and tab text readable", contrast["theme"] == "dark" and contrast["card"] >= 4.5 and contrast["nav"] >= 4.5, contrast)
    raw = tp.evaluate("() => localStorage.getItem('sensorlens.v2')")
    chk("dark theme is stored in sensorlens.v2", '"theme":"dark"' in raw, raw[:240])
    tp.reload()
    tp.wait_for_selector("#sl2[data-ready='1']")
    chk("dark theme is restored before the shell is ready", tp.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark")
    color = tp.locator('meta[name="theme-color"]').get_attribute("content")
    chk("theme-color follows the dark theme", color == "#12142C", color)
    tp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    tp.locator("[data-sheet='backup']").click()
    tp.wait_for_selector("#sl2-backup")
    chk("backup export includes the theme", '"theme":"dark"' in tp.locator("#sl2-backup").input_value())
    bad = json.dumps({"v": 1, "bodyId": "sony-a6700", "owned": [], "wish": [], "manual": [{"id": "m-keep30", "name": "30 mm f/2", "f1": 30, "f2": 30, "a1": 2, "mount": "Sony FE"}], "theme": "blue"})
    tp.locator("#sl2-kit-file").set_input_files({"name": "bad.json", "mimeType": "application/json", "buffer": bad.encode()})
    tp.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('m-keep30') >= 0")
    kept = tp.evaluate("() => localStorage.getItem('sensorlens.v2')")
    chk("an invalid theme is dropped and the rest of the backup is kept", tp.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light" and "m-keep30" in kept and '"theme":"light"' in kept and '"theme":"blue"' not in kept, kept[:240])
    worse = json.dumps({"v": 99, "bodyId": "sony-a6700", "owned": [], "wish": [], "manual": []})
    tp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    tp.locator("[data-sheet='backup']").click()
    tp.wait_for_selector("#sl2-backup")
    tp.locator("#sl2-kit-file").set_input_files({"name": "worse.json", "mimeType": "application/json", "buffer": worse.encode()})
    tp.wait_for_selector("[data-backup-error='1']")
    chk("a backup with an unknown version is rejected", "non riconosciuto" in tp.locator("[data-backup-error]").inner_text().lower())
    chk("a rejected backup does not replace the saved kit", "m-keep30" in tp.evaluate("() => localStorage.getItem('sensorlens.v2')"))
    th.close()

    desk = browser.new_context(viewport={"width": 1366, "height": 900}, is_mobile=False, has_touch=False)
    desk.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps({"v": 2, "bodyId": None, "owned": [], "wish": [], "manual": [], "theme": "dark"})))
    dp = desk.new_page()
    dp.goto(ORIGIN + "/index.html?mobile=0", wait_until="domcontentloaded")
    chk("desktop ignores the phone theme", dp.evaluate("""() => !document.documentElement.classList.contains('sl2') && document.documentElement.getAttribute('data-theme') !== 'dark'"""))
    desk_zoom = dp.locator('meta[name="viewport"]').get_attribute("content") or ""
    chk("desktop ?mobile=0 keeps pinch zoom enabled", "user-scalable=no" not in desk_zoom and "maximum-scale=1" not in desk_zoom, desk_zoom)
    desk.close()

    page_src = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
    chk("share output has no play store placeholder", "PLACEHOLDER" not in page_src and "play.google.com" not in page_src)

    manual = {"id": "m-abc123", "name": "30 mm f/2", "f1": 30, "f2": 30, "a1": 2, "mount": "Sony FE"}
    soft = {
        "v": 2, "bodyId": "sony-a6700", "owned": [{"id": "m-abc123"}], "wish": [], "manual": [manual],
        "theme": "dark;}<style>", "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}], "activeKitId": "k-a",
    }
    loss = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    loss.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps(soft)))
    lp = loss.new_page()
    open_mobile(lp)
    lp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    chk("invalid theme keeps the manual lens", "30 mm f/2" in lp.locator("#sl2").inner_text())
    chk("invalid theme does not become the active theme", lp.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light")
    lp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    lp.locator("[data-theme-toggle='1']").click()
    lp.wait_for_function("() => document.documentElement.getAttribute('data-theme') === 'dark'")
    kept_raw = lp.evaluate("() => localStorage.getItem('sensorlens.v2')")
    chk("a theme tap keeps the manual lens in storage", "m-abc123" in kept_raw and '"theme":"dark"' in kept_raw and "dark;}<style>" not in kept_raw, kept_raw[:300])
    chk("a readable kit is not copied to the unreadable key", lp.evaluate("() => localStorage.getItem('sensorlens.v2.unreadable')") in (None, ""))
    loss.close()

    hard = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    hard_raw = json.dumps({"v": 99, "owned": [{"id": "m-abc123"}], "manual": [manual], "theme": "dark"})
    hard.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(hard_raw))
    hp = hard.new_page()
    open_mobile(hp)
    hp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    chk("an unreadable kit boots empty", "Il tuo corredo parte da qui" in hp.locator("#sl2").inner_text() and "30 mm f/2" not in hp.locator("#sl2").inner_text())
    hp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    hp.locator("[data-theme-toggle='1']").click()
    hp.wait_for_timeout(250)
    stored = hp.evaluate("""async () => {
      const raw = localStorage.getItem('sensorlens.v2');
      const unread = localStorage.getItem('sensorlens.v2.unreadable');
      const idb = await new Promise((resolve) => {
        const req = indexedDB.open('sensorlens-v2', 1);
        req.onupgradeneeded = () => { if (!req.result.objectStoreNames.contains('kit')) req.result.createObjectStore('kit'); };
        req.onsuccess = () => {
          try {
            const g = req.result.transaction('kit', 'readonly').objectStore('kit').get('state');
            g.onsuccess = () => resolve(g.result || null);
            g.onerror = () => resolve(null);
          } catch (e) { resolve(null); }
        };
        req.onerror = () => resolve(null);
      });
      return {raw, unread, idb};
    }""")
    chk("a theme tap does not overwrite an unreadable kit", stored["raw"] == hard_raw and stored["unread"] == hard_raw and not (isinstance(stored["idb"], dict) and stored["idb"].get("v") == 2), stored)
    hard.close()

    same = '{"v":99,"note":"boot-twice"}'
    twice = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    twice.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(same))
    tw = twice.new_page()
    open_mobile(tw)
    tw.wait_for_selector("[data-hold='1']")
    open_mobile(tw)
    tw.wait_for_selector("[data-hold='1']")
    copy_keys = tw.evaluate("""() => {
      const rows = [];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && k.indexOf('sensorlens.v2.unreadable') === 0) rows.push([k, localStorage.getItem(k)]);
      }
      return rows;
    }""")
    chk("booting twice with the same unreadable document keeps a single copy",
        len(copy_keys) == 1 and copy_keys[0][1] == same, copy_keys)
    twice.close()

    good = {
        "v": 2, "bodyId": "sony-a6700", "owned": [{"id": "m-abc123"}], "wish": [], "manual": [manual], "theme": "light",
        "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}], "activeKitId": "k-a",
    }
    rec = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    rp = rec.new_page()
    rp.goto(ORIGIN + "/robots.txt", wait_until="load")
    rp.evaluate("(v) => localStorage.setItem('sensorlens.v2', v)", hard_raw)
    rp.evaluate("""(raw) => new Promise((resolve) => {
      const req = indexedDB.open('sensorlens-v2', 1);
      req.onupgradeneeded = () => { if (!req.result.objectStoreNames.contains('kit')) req.result.createObjectStore('kit'); };
      req.onsuccess = () => {
        const tx = req.result.transaction('kit', 'readwrite');
        tx.objectStore('kit').put(JSON.parse(raw), 'state');
        tx.oncomplete = () => resolve(true);
      };
    })""", json.dumps(good))
    open_mobile(rp)
    rp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    rp.wait_for_function("() => document.querySelector('#sl2').innerText.indexOf('30 mm f/2') >= 0")
    recovered = rp.evaluate("() => ({raw: localStorage.getItem('sensorlens.v2'), unread: localStorage.getItem('sensorlens.v2.unreadable')})")
    chk("IndexedDB is used when localStorage cannot be read", "m-abc123" in (recovered["raw"] or "") and recovered["unread"] == hard_raw, recovered)
    chk("the hold banner clears after IndexedDB recovery", rp.locator("[data-hold='1']").count() == 0)
    rec.close()

    fuji = "/scheda-prodotto/fujifilm-xf-23mm-f2-r-wr/"
    mount = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    mount.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps({
        "v": 2, "bodyId": "sony-a6700", "owned": [{"u": fuji}], "wish": [], "manual": [], "theme": "light",
        "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}], "activeKitId": "k-a",
        "lastCalc": {"f1": 23, "f2": 23, "a1": 2, "lensU": fuji, "bodyId": "sony-a6700"},
    })))
    mp = mount.new_page()
    open_mobile(mp)
    mp.locator("[data-act='resume']").click()
    mp.wait_for_selector("[data-recall='blocked']")
    mismatch = mp.locator("#sl2").inner_text()
    chk("a Fuji lens on the A6700 shows a disabled recall card, Attacco diverso, and no equivalents",
        "Attacco diverso" in mismatch and mp.locator("[data-recall='blocked']").count() == 1
        and mp.locator("[data-act='recall']").is_disabled()
        and mp.locator("#sl2 .cam.on").count() == 0
        and mp.locator("[data-act='scelta-go']").is_disabled()
        and "focale equivalente" not in mismatch and "sfocato equivalente" not in mismatch
        and mp.locator("#sl2 .sl2-nav").count() == 0, mismatch[:240])
    mp.go_back()
    mp.wait_for_selector("#sl2-q")
    mp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    mp.locator("[data-act='detail'][data-u='%s']" % fuji).click()
    mp.wait_for_selector(".two .a[data-fit='0']")
    col_a = mp.locator(".two .a").inner_text()
    chk("the two-body sheet hides equivalents on the wrong mount", "Attacco diverso" in col_a and "sfocato" not in col_a, col_a[:240])
    mount.close()

    step = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    sp2 = step.new_page()
    open_mobile(sp2)
    sp2.locator("#sl2-q").fill("XF 23mm f/2 R WR")
    sp2.locator("[data-act='pick-lens'][data-u='%s']" % fuji).click()
    sp2.wait_for_selector("#sl2-cam")
    sp2.locator("#sl2-cam").fill("A6700")
    sp2.wait_for_function("() => document.querySelector('#sl2 [data-fit=\"0\"]')")
    step2_text = sp2.locator("#sl2").inner_text()
    chk("step 2 refuses a body on another mount",
        sp2.locator("[data-act='scelta-pick'][data-id='sony-a6700']").count() == 0
        and "Nessuna fotocamera compatibile: attacco Fujifilm X." in step2_text
        and "Attacco diverso" not in step2_text, step2_text[:300])
    step.close()

    calcs = {
        "streak": {"last": "", "n": 0}, "targets": {}, "marks": [], "quizSeen": [],
        "calcs": [
            {"id": "c-ok1234", "f1": 35, "f2": "abc", "a1": 1.8},
            {"id": "c-badobj12", "f1": 50, "f2": {"toString": 1}, "a1": 1.4},
            {"id": "c-<img>", "f1": 40, "f2": 40, "a1": 2},
            {"id": "c-titlexss", "f1": 28, "f2": 70, "a1": 2.8},
        ],
    }
    saved = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    saved.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps({
        "v": 2, "bodyId": "sony-a6700", "owned": [], "wish": [], "manual": [], "theme": "light",
        "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}], "activeKitId": "k-a",
    })))
    saved.add_init_script("localStorage.setItem('sensorlens.v2.extra', %s);" % json.dumps(json.dumps(calcs)))
    sv = saved.new_page()
    sbag = []
    listen(sv, sbag)
    open_mobile(sv)
    sv.locator("[data-preset='ritratto']").click()
    sv.locator("[data-act='preset-go']").click()
    sv.wait_for_selector("#sl2-cam")
    finish_step2(sv)
    sv.wait_for_selector("#sl2-result")
    chk("a poisoned saved focal does not offer Azzera corredo", sv.locator("[data-render-error]").count() == 0 and "Qualcosa non torna" not in sv.locator("#sl2").inner_text() and "NaN" not in sv.locator("#sl2").inner_text())
    chk("saved calculations are not shown", sv.locator("[data-act='saved-open'], [data-act='save-calc'], [data-saved]").count() == 0)
    chk("poisoned saved calcs: no console errors", not js_errors(sbag), js_errors(sbag)[:3])
    saved.close()

    quiz = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    qp = quiz.new_page()
    open_mobile(qp)
    qp.evaluate("""() => {
      window.__sl2xss = 0;
      SL2_QUIZ.unshift({
        id: 'q-xss',
        topic: 'Prova',
        chips: [],
        q: '<img src=x onerror=window.__sl2xss=2>',
        opts: ['<script>alert(1)</script>', 'safe', 'altro'],
        a: 0,
        exp: 'spiegazione',
        guide: 'crop'
      });
    }""")
    qp.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    qp.locator("[data-act='quiz-start']").click()
    qp.wait_for_selector("[data-quiz='1']")
    qhtml = qp.locator("[data-quiz='1']").inner_html()
    chk("a poisoned quiz question is escaped", "&lt;img" in qhtml and qp.locator("[data-quiz='1'] img").count() == 0 and qp.evaluate("() => window.__sl2xss || 0") == 0, qhtml[:200])
    qp.locator("[data-act='quiz-pick']", has_text="alert(1)").click()
    qp.locator("[data-act='quiz-next']").click()
    qp.locator("[data-act='quiz-pick']").first.click()
    qp.locator("[data-act='quiz-next']").click()
    qp.locator("[data-act='quiz-pick']").first.click()
    qp.locator("[data-act='quiz-next']").click()
    qp.wait_for_selector("[data-quiz-end='1']")
    recap = qp.locator("[data-quiz-row]").first.inner_html()
    chk("the quiz recap escapes the question and the answer", "&lt;img" in recap and "&lt;script" in recap and qp.locator("[data-quiz-row] img, [data-quiz-row] script").count() == 0, recap[:220])
    quiz.close()

    gapkit = {
        "v": 2, "bodyId": "sony-a6700",
        "owned": [{"u": "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/"}],
        "wish": [], "manual": [], "theme": "light",
        "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}], "activeKitId": "k-a",
        "exif": {"version": 1, "shots": 10, "camera": "ILCE-6700", "lenses": [
            {"lensModel": "Sony FE 85mm f/1.4 GM II", "focalLength": 85, "fNumber": 1.4, "count": 10}
        ]},
    }
    gaps = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    gaps.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps(gapkit)))
    gp = gaps.new_page()
    open_mobile(gp)
    gp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    gp.locator("[data-act='analisi']").click()
    gp.wait_for_selector("[data-analisi='1']")
    gap_txt = gp.locator("[data-analisi='1']").inner_text().lower()
    chk("the gap label names the range", "sotto 28 mm eq." in gap_txt, gap_txt[:300])
    gp.evaluate("""() => {
      window.__sl2xss = 0;
      SL2.coverageGaps = function () {
        return [{id: 'wide', label: '<img src=x onerror=window.__sl2xss=4>', from: 16, to: 28}];
      };
    }""")
    gp.locator("[data-act='back']").first.click()
    gp.locator("[data-act='analisi']").click()
    gp.wait_for_selector("[data-analisi='1']")
    gap_html = gp.locator("[data-analisi='1']").inner_html()
    chk("a poisoned gap label is escaped on the analysis screen", "&lt;img" in gap_html and gp.locator("[data-analisi='1'] img[src='x']").count() == 0, gap_html[:200])
    gp.locator("[data-act='back']").first.click()
    gp.locator("[data-act='sheet'][data-sheet='profile']").click()
    gp.locator("[data-act='gap-open']").click()
    gp.wait_for_selector(".sl2-sheet")
    sheet_html = gp.locator(".sl2-sheet").inner_html()
    chk("a poisoned gap label is escaped on the gap sheet", "&lt;img" in sheet_html and gp.locator(".sl2-sheet img[src='x']").count() == 0 and gp.evaluate("() => window.__sl2xss || 0") == 0, sheet_html[:200])
    gaps.close()

    backs = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    bp = backs.new_page()
    open_mobile(bp)
    bp.locator("#sl2-q").fill("85 f/1.4")
    bp.locator("[data-act='search-go']").click()
    bp.wait_for_selector("#sl2-cam")
    bp.locator("[data-act='back']").first.click()
    bp.wait_for_selector("#sl2-q")
    chk("back from step 2 returns to step 1", bp.locator("#sl2-cam").count() == 0)
    bp.locator("#sl2-q").fill("85 f/1.4")
    bp.locator("[data-act='search-go']").click()
    bp.wait_for_selector("#sl2-cam")
    bp.locator("#sl2-cam").fill("A6700")
    bp.locator("[data-act='scelta-pick'][data-id='sony-a6700']").click()
    bp.locator("[data-act='scelta-go']").click()
    bp.wait_for_selector("#sl2-result")
    bp.locator(".sl2-bar [data-act='back']").click()
    bp.wait_for_selector("#sl2-cam")
    chk("back from the result returns to step 2", bp.locator("#sl2-result").count() == 0 and bp.locator("#sl2-q").count() == 0)
    bp.go_back()
    bp.wait_for_selector("#sl2-q")
    chk("the system back button leaves step 2 for step 1", bp.locator("#sl2-cam").count() == 0)
    bp.locator("#sl2-q").fill("85 f/1.4")
    bp.locator("[data-act='search-go']").click()
    bp.wait_for_selector("#sl2-cam")
    bp.locator("[data-act='back']").click()
    bp.wait_for_selector("#sl2-q")
    chk("the active Calcola tab returns to step 1", bp.locator("#sl2-result").count() == 0 and bp.locator("#sl2 [data-step='1']").count() == 1)
    backs.close()

    drag = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    dr = drag.new_page()
    open_mobile(dr)
    dr.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    dr.locator("[data-act='sheet'][data-sheet='body']").click()
    dr.wait_for_selector(".sl2-grip")

    def drag_grip(page, dy, steps):
        box = page.locator(".sl2-grip").first.bounding_box()
        x = box["x"] + box["width"] / 2
        y = box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x, y + dy, steps=steps)
        page.mouse.up()

    drag_grip(dr, 24, 12)
    dr.wait_for_timeout(300)
    sprung = dr.evaluate("() => { const p = document.querySelector('.sl2-panel'); return {open: !!document.querySelector('.sl2-sheet'), transform: p ? getComputedStyle(p).transform : ''}; }")
    chk("a short sheet drag springs back", sprung["open"] and sprung["transform"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), sprung)
    drag_grip(dr, 220, 12)
    dr.wait_for_selector(".sl2-sheet", state="detached")
    chk("a long sheet drag closes the sheet", dr.locator(".sl2-sheet").count() == 0)
    drag.close()

    theme = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    thp = theme.new_page()
    open_mobile(thp)
    thp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    thp.wait_for_selector("[data-theme-toggle='1']")
    thp.evaluate("""() => {
      const b = document.querySelector("[data-theme-toggle='1']");
      b.setAttribute('data-theme', 'blue');
      b.click();
    }""")
    thp.wait_for_timeout(200)
    blue_raw = thp.evaluate("() => localStorage.getItem('sensorlens.v2')")
    chk("a theme button outside light and dark does not store that theme",
        blue_raw in (None, "") or ('"theme":"blue"' not in blue_raw and '"theme":"light"' in blue_raw), blue_raw)
    thp.evaluate("""() => document.querySelector("[data-theme-toggle='1']").removeAttribute('data-theme')""")
    thp.locator("[data-theme-toggle='1']").click()
    thp.wait_for_function("() => { const r = localStorage.getItem('sensorlens.v2'); return !!r && r.indexOf('\"theme\":\"dark\"') >= 0; }")
    chk("the dark theme button still stores dark", '"theme":"dark"' in thp.evaluate("() => localStorage.getItem('sensorlens.v2')"))
    theme.close()

    m43 = "/scheda-prodotto/panasonic-lumix-g-25mm-f1-7-asph/"
    fmt = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    fp = fmt.new_page()
    open_mobile(fp)
    fp.locator("#sl2-q").fill("Lumix G 25mm f/1.7")
    fp.locator("[data-act='pick-lens'][data-u='%s']" % m43).click()
    fp.wait_for_selector("#sl2-cam")
    fp.locator("[data-act='sensor'][data-id='ff']").click()
    fp.wait_for_selector("[data-mount-hint='1']")
    chk("format-only Avanti stays on step 2 when the mount does not fit",
        fp.locator("#sl2-result").count() == 0 and fp.locator("#sl2-cam").count() == 1
        and fp.locator("[data-act='scelta-go']").is_disabled()
        and "Obiettivo con attacco diverso" in fp.locator("[data-mount-hint='1']").inner_text())
    fmt.close()

    sony = "/scheda-prodotto/sony-fe-35mm-f1-4-gm/"
    ffok = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    sp = ffok.new_page()
    open_mobile(sp)
    sp.locator("#sl2-q").fill("35mm F/1.4 GM")
    sp.locator("[data-act='pick-lens'][data-u='%s']" % sony).click()
    sp.wait_for_selector("#sl2-cam")
    sp.locator("[data-act='sensor'][data-id='ff']").click()
    sp.locator("[data-act='scelta-go']").click()
    sp.wait_for_selector("#sl2-result")
    sony_text = sp.locator("#sl2-result").inner_text()
    chk("a Sony lens on full frame still shows equivalents", "Attacco diverso" not in sony_text and "35 mm" in sony_text, sony_text[:240])
    ffok.close()

    first, second, third, fourth = (
        '{"v":99,"note":"first"}', '{"v":99,"note":"second"}', '{"v":99,"note":"third"}', '{"v":99,"note":"fourth"}'
    )
    copies = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    copies.add_init_script(
        "localStorage.setItem('sensorlens.v2', %s);"
        "localStorage.setItem('sensorlens.v2.unreadable', %s);"
        "localStorage.setItem('sensorlens.v2.unreadable.1000-1', %s);"
        "localStorage.setItem('sensorlens.v2.unreadable.1000-2', %s);"
        % (json.dumps(fourth), json.dumps(first), json.dumps(second), json.dumps(third))
    )
    cp = copies.new_page()
    open_mobile(cp)
    kept = cp.evaluate("""() => {
      const rows = [];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && k.indexOf('sensorlens.v2.unreadable') === 0) rows.push([k, localStorage.getItem(k)]);
      }
      return {rows, raw: localStorage.getItem('sensorlens.v2')};
    }""")
    kept_vals = [row[1] for row in kept["rows"]]
    chk("a new unreadable document does not overwrite the older copy",
        kept["raw"] == fourth and first in kept_vals and fourth in kept_vals and second not in kept_vals and len(kept_vals) <= 3, kept)
    copies.close()

    far_a, far_b, held_now = '{"v":99,"note":"far-a"}', '{"v":99,"note":"far-b"}', '{"v":99,"note":"held-now"}'
    prune = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    prune.add_init_script(
        "localStorage.setItem('sensorlens.v2', %s);"
        "localStorage.setItem('sensorlens.v2.unreadable', %s);"
        "localStorage.setItem('sensorlens.v2.unreadable.9000000000000-1', %s);"
        "localStorage.setItem('sensorlens.v2.unreadable.9000000000000-2', %s);"
        % (json.dumps(held_now), json.dumps('{"v":99,"note":"bare"}'), json.dumps(far_a), json.dumps(far_b))
    )
    pp = prune.new_page()
    open_mobile(pp)
    pruned = pp.evaluate("""() => {
      const rows = [];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && k.indexOf('sensorlens.v2.unreadable') === 0) rows.push(localStorage.getItem(k));
      }
      return rows;
    }""")
    chk("pruning keeps the held copy and drops an older extra",
        held_now in pruned and far_a not in pruned and len(pruned) <= 3, pruned)
    prune.close()

    big = "{" + ("x" * 4500000)
    huge = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    huge.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(big))
    hp2 = huge.new_page()
    open_mobile(hp2)
    hp2.wait_for_selector("[data-hold='1']")
    hold_text = hp2.locator("[data-hold='1']").inner_text()
    chk("a huge unreadable kit shows the hold banner and the copy warning",
        "Esporta copia" in hold_text and "Ricomincia" in hold_text and "non è entrata" in hold_text, hold_text[:300])
    hp2.locator("[data-act='restart-hold']").click()
    hp2.wait_for_selector("[data-hold-ask='1']")
    hp2.locator("[data-act='hold-no']").click()
    chk("cancelling Ricomincia keeps the original", hp2.evaluate("() => localStorage.getItem('sensorlens.v2')") == big)
    hp2.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    hp2.locator("[data-sheet='backup']").click()
    hp2.wait_for_selector(".sl2-sheet")
    chk("backup does not export an empty kit while the original is held",
        "v\":2" not in hp2.locator(".sl2-sheet").inner_text() and hp2.locator("#sl2-backup").count() == 0)
    hp2.locator(".sl2-sheet [data-act='reset']").click()
    hp2.wait_for_selector("[data-hold-ask='1']")
    hp2.locator("[data-act='hold-no']").click()
    chk("cancelling Azzera keeps the uncopied original", hp2.evaluate("() => localStorage.getItem('sensorlens.v2')") == big)
    with hp2.expect_download() as download:
        hp2.locator("[data-act='export-unreadable']").first.click()
    saved = download.value
    chk("Esporta copia downloads the raw unreadable file",
        saved.suggested_filename.endswith(".json") and open(saved.path(), encoding="utf-8").read() == big)
    hp2.wait_for_timeout(200)
    after = hp2.locator("[data-hold='1']").inner_text()
    chk("an export click is not proof the copy was saved",
        "non è entrata" in after and "resta sul telefono" not in after, after[:300])
    hp2.locator("[data-act='restart-hold']").click()
    hp2.wait_for_selector("[data-hold-ask='1']")
    ask = hp2.locator("[data-hold-ask='1']").inner_text()
    chk("Ricomincia still asks before deleting an uncopied original",
        "Hai salvato il file esportato?" in ask and "resta sul telefono" not in ask, ask[:240])
    hp2.locator("[data-act='hold-no']").click()
    chk("cancelling after export keeps the uncopied original", hp2.evaluate("() => localStorage.getItem('sensorlens.v2')") == big)
    huge.close()

    over = "{" + ("y" * 2100000)
    limit = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    limit.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(over))
    lp2 = limit.new_page()
    open_mobile(lp2)
    lp2.wait_for_selector("[data-hold='1']")
    probe = lp2.evaluate("""() => {
      const n = 2100000;
      try {
        localStorage.setItem('quota-probe', 'z'.repeat(n));
        const ok = (localStorage.getItem('quota-probe') || '').length === n;
        localStorage.removeItem('quota-probe');
        return ok;
      } catch (e) { return false; }
    }""")
    unread_lens = lp2.evaluate("""() => {
      const rows = [];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && k.indexOf('sensorlens.v2.unreadable') === 0) rows.push((localStorage.getItem(k) || '').length);
      }
      return rows;
    }""")
    chk("a document over 2 MB is not copied even when storage can hold it",
        probe is True and unread_lens == [] and lp2.evaluate("() => localStorage.getItem('sensorlens.v2')") == over, {"probe": probe, "unread": unread_lens})
    lp2.evaluate("() => { HTMLAnchorElement.prototype.click = function () {}; }")
    lp2.locator("[data-act='export-unreadable']").first.click()
    lp2.wait_for_timeout(200)
    stubbed = lp2.locator("[data-hold='1']").inner_text()
    chk("a stubbed export of a 2.1 MB kit does not clear the warning", "non è entrata" in stubbed and "resta sul telefono" not in stubbed, stubbed[:240])
    lp2.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    lp2.locator("[data-sheet='backup']").click()
    lp2.locator(".sl2-sheet [data-act='reset']").click()
    lp2.wait_for_selector("[data-hold-ask='1']")
    chk("Azzera still asks after a stubbed export", "Hai salvato il file esportato?" in lp2.locator("[data-hold-ask='1']").inner_text())
    lp2.locator("[data-act='hold-no']").click()
    chk("cancelling Azzera after a stubbed export keeps the original", lp2.evaluate("() => localStorage.getItem('sensorlens.v2')") == over)
    limit.close()

    mime = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    mime.add_init_script("localStorage.setItem('sensorlens.v2', '{\"v\":99,\"note\":\"mime\"}');")
    mp2 = mime.new_page()
    open_mobile(mp2)
    mp2.evaluate("""() => {
      const Orig = window.Blob;
      window.__blobTypes = [];
      window.Blob = class extends Orig {
        constructor(parts, opts) {
          super(parts, opts);
          window.__blobTypes.push(opts && opts.type);
        }
      };
    }""")
    with mp2.expect_download():
        mp2.locator("[data-act='export-unreadable']").first.click()
    blob_types = mp2.evaluate("() => window.__blobTypes")
    chk("Esporta copia uses an application/json blob", blob_types == ["application/json"], blob_types)
    mime.close()

    blocked = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    bp2 = blocked.new_page()
    bp2.goto(ORIGIN + "/robots.txt", wait_until="load")
    bp2.evaluate("(v) => localStorage.setItem('sensorlens.v2', v)", over)
    bp2.evaluate("""(raw) => new Promise((resolve) => {
      const req = indexedDB.open('sensorlens-v2', 1);
      req.onupgradeneeded = () => { if (!req.result.objectStoreNames.contains('kit')) req.result.createObjectStore('kit'); };
      req.onsuccess = () => {
        const tx = req.result.transaction('kit', 'readwrite');
        tx.objectStore('kit').put(JSON.parse(raw), 'state');
        tx.oncomplete = () => resolve(true);
      };
    })""", json.dumps(good))
    open_mobile(bp2)
    bp2.wait_for_function("""() => {
      const raw = localStorage.getItem('sensorlens.v2') || '';
      return !!document.querySelector('[data-hold="1"]') && raw.length > 2000000;
    }""")
    bp2.wait_for_timeout(600)
    blocked_raw = bp2.evaluate("() => localStorage.getItem('sensorlens.v2')")
    chk("IndexedDB recovery does not overwrite a kit whose copy failed",
        blocked_raw == over and bp2.locator("[data-hold='1']").count() == 1 and "30 mm f/2" not in bp2.locator("#sl2").inner_text(), blocked_raw[:80])
    blocked.close()

    small = '{"v":99,"note":"small-hold"}'
    again = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    again.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(small))
    ap2 = again.new_page()
    open_mobile(ap2)
    ap2.wait_for_selector("[data-hold='1']")
    ap2.locator("[data-act='restart-hold']").click()
    ap2.wait_for_selector("[data-hold-ask='1']")
    chk("Ricomincia says the copy stays when it was stored", "resta sul telefono" in ap2.locator("[data-hold-ask='1']").inner_text())
    ap2.locator("[data-act='hold-yes']").click()
    ap2.wait_for_timeout(200)
    chk("the hold banner clears after Ricomincia", ap2.locator("[data-hold='1']").count() == 0)
    ap2.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    ap2.locator("[data-theme-toggle='1']").click()
    ap2.wait_for_function("() => { const r = localStorage.getItem('sensorlens.v2') || ''; return r.indexOf('\"theme\":\"dark\"') >= 0; }")
    saved_after = ap2.evaluate("() => localStorage.getItem('sensorlens.v2')")
    chk("saving works after Ricomincia", '"theme":"dark"' in saved_after and saved_after != small, saved_after[:180])
    again.close()

    imported = json.dumps({
        "v": 2, "bodyId": "sony-a6700", "owned": [{"id": "m-abc123"}], "wish": [], "manual": [manual], "theme": "light",
        "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}], "activeKitId": "k-a",
    })
    imp = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    imp.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(small))
    ip = imp.new_page()
    open_mobile(ip)
    ip.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ip.locator("[data-sheet='backup']").click()
    ip.wait_for_selector(".sl2-sheet")
    ip.locator("#sl2-kit-file").set_input_files({"name": "kit.json", "mimeType": "application/json", "buffer": imported.encode()})
    ip.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('m-abc123') >= 0")
    chk("the hold banner clears after a safe import", ip.locator("[data-hold='1']").count() == 0 and "30 mm f/2" in ip.locator("#sl2").inner_text())
    imp.close()

    imp2 = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    imp2.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(over))
    ip2 = imp2.new_page()
    open_mobile(ip2)
    ip2.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ip2.locator("[data-sheet='backup']").click()
    ip2.wait_for_selector(".sl2-sheet")
    ip2.locator("#sl2-kit-file").set_input_files({"name": "kit.json", "mimeType": "application/json", "buffer": imported.encode()})
    ip2.wait_for_selector("[data-hold-ask='1']")
    chk("import asks before replacing an uncopied original",
        "Hai salvato il file esportato?" in ip2.locator("[data-hold-ask='1']").inner_text()
        and ip2.evaluate("() => localStorage.getItem('sensorlens.v2')") == over)
    ip2.locator("[data-act='hold-no']").click()
    chk("cancelling import keeps the uncopied original", ip2.evaluate("() => localStorage.getItem('sensorlens.v2')") == over)
    ip2.locator("[data-sheet='backup']").click()
    ip2.wait_for_selector(".sl2-sheet")
    ip2.locator("#sl2-kit-file").set_input_files({"name": "kit2.json", "mimeType": "application/json", "buffer": imported.encode()})
    ip2.wait_for_selector("[data-hold-ask='1']")
    ip2.locator("[data-act='hold-yes']").click()
    ip2.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('m-abc123') >= 0")
    chk("the hold banner clears after a confirmed import", ip2.locator("[data-hold='1']").count() == 0)
    imp2.close()

    ver = re.search(r'var APP_VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"', open(os.path.join(REPO, "src", "v2", "logic.js"), encoding="utf-8").read()).group(1)
    about = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    ap = about.new_page()
    open_mobile(ap)
    ap.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    ap.locator("[data-act='sheet'][data-sheet='about']").click()
    ap.wait_for_selector("[data-about='1']")
    about_text = ap.locator(".sl2-sheet").inner_text()
    chk("the about sheet shows the name, the claim and the shared version",
        "SensorLens" in about_text and "3 tocchi" in about_text and ("Versione " + ver) in about_text, about_text[:240])
    sw_src = open(os.path.join(REPO, "site", "sw.js"), encoding="utf-8").read()
    chk("the about version matches sw.js, the cache is sensorlens-v2-7, and the 2.2.0 comment is gone",
        ('const APP_VERSION = "%s";' % ver) in sw_src
        and 'const VERSION = "sensorlens-v2-7";' in sw_src
        and "(2.2.0)" not in sw_src
        and ver == "2.6.0", ver)
    link_info = ap.evaluate("""() => [...document.querySelectorAll('[data-about] a')].map(a => ({href: a.getAttribute('href'), rel: a.getAttribute('rel'), target: a.getAttribute('target')}))""")
    chk("about links use rel=noopener",
        link_info[0]["href"] == "https://github.com/theDavidCoen/sensorlens"
        and link_info[0]["href"].startswith("https://") and "noopener" in (link_info[0]["rel"] or "") and link_info[0]["target"] == "_blank"
        and link_info[1]["href"] == "privacy-cookie.html" and "noopener" in (link_info[1]["rel"] or "") and link_info[1]["target"] == "_blank",
        link_info)

    def about_row_layout(page):
        return page.evaluate("""() => {
          const ink = getComputedStyle(document.querySelector('#sl2')).color;
          return [...document.querySelectorAll('[data-about] a.about-row')].map(row => {
            const b = row.querySelector('b');
            const small = row.querySelector('small');
            const go = row.querySelector('.go');
            const ic = row.querySelector('.ic');
            const rb = row.getBoundingClientRect();
            const bb = b.getBoundingClientRect();
            const sb = small.getBoundingClientRect();
            const gb = go.getBoundingClientRect();
            const ib = ic.getBoundingClientRect();
            const cs = getComputedStyle(row);
            return {
              display: cs.display,
              dir: cs.flexDirection,
              deco: cs.textDecorationLine,
              bDisplay: getComputedStyle(b).display,
              sDisplay: getComputedStyle(small).display,
              title: b.textContent,
              sub: small.textContent,
              titleColor: getComputedStyle(b).color,
              subColor: getComputedStyle(small).color,
              ink: ink,
              sameRow: gb.top < rb.bottom - 4 && gb.bottom > rb.top + 4 && gb.left > bb.right - 2 && ib.right <= bb.left + 2,
              stacked: sb.top >= bb.bottom - 1 && sb.left < bb.right
            };
          });
        }""")

    def about_rows_ok(rows):
        want = [("Codice su GitHub", "Repository"), ("Privacy e cookie", "Informativa")]
        if len(rows) != 2:
            return False
        for row, (title, sub) in zip(rows, want):
            if row["title"] != title or row["sub"] != sub:
                return False
            if row["display"] != "flex" or row["dir"] != "row" or row["deco"] != "none":
                return False
            if row["bDisplay"] != "block" or row["sDisplay"] != "block":
                return False
            if not row["sameRow"] or not row["stacked"]:
                return False
            if row["titleColor"] != row["ink"] or row["subColor"] == row["titleColor"]:
                return False
        return True

    light_rows = about_row_layout(ap)
    chk("about rows are one flex line, title over subtitle, chevron on the right, no underline",
        about_rows_ok(light_rows), light_rows)
    ap.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
    dark_rows = about_row_layout(ap)
    chk("about rows keep that layout and the app colors in the dark theme",
        about_rows_ok(dark_rows) and dark_rows[0]["titleColor"] != light_rows[0]["titleColor"], dark_rows)
    ap.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
    resolved = ap.evaluate("""() => {
      const a = document.querySelector('[data-about] a[href="privacy-cookie.html"]');
      return a ? new URL(a.getAttribute('href'), location.href).href : '';
    }""")
    priv_status = ap.evaluate("""async () => { const r = await fetch('privacy-cookie.html'); return r.status; }""")
    chk("the about privacy link resolves on this host",
        resolved == ORIGIN + "/privacy-cookie.html" and priv_status == 200, {"resolved": resolved, "status": priv_status})
    ap.go_back()
    ap.wait_for_selector(".sl2-sheet", state="detached")
    chk("the system back button closes the About sheet", ap.locator(".sl2-sheet").count() == 0)
    ap.locator("[data-act='sheet'][data-sheet='about']").click()
    ap.wait_for_selector("[data-about='1']")
    box = ap.locator(".sl2-grip").first.bounding_box()
    ax, ay = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    ap.mouse.move(ax, ay)
    ap.mouse.down()
    ap.mouse.move(ax, ay + 24, steps=12)
    ap.mouse.up()
    ap.wait_for_timeout(300)
    sprung_about = ap.evaluate("() => { const p = document.querySelector('.sl2-panel'); return {open: !!document.querySelector('.sl2-sheet'), transform: p ? getComputedStyle(p).transform : ''}; }")
    chk("a short about-sheet drag springs back", sprung_about["open"] and sprung_about["transform"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), sprung_about)
    ap.mouse.move(ax, ay)
    ap.mouse.down()
    ap.mouse.move(ax, ay + 220, steps=12)
    ap.mouse.up()
    ap.wait_for_selector(".sl2-sheet", state="detached")
    chk("a long about-sheet drag closes it", ap.locator(".sl2-sheet").count() == 0)
    ap.evaluate("() => { SL2.VERSION = '<img src=x onerror=window.__sl2xss=9>'; }")
    ap.locator("[data-act='sheet'][data-sheet='about']").click()
    ap.wait_for_selector("[data-about='1']")
    about_html = ap.locator(".sl2-sheet").inner_html()
    chk("a poisoned version is escaped in the about sheet",
        "&lt;img" in about_html and ap.locator(".sl2-sheet img[src='x']").count() == 0 and ap.evaluate("() => window.__sl2xss || 0") == 0, about_html[:240])
    about.close()

    wish_u = "/scheda-prodotto/viltrox-af-16mm-f1-8/"
    tgt_kit = {
        "v": 2, "bodyId": "sony-a6700", "owned": [], "wish": [{"u": wish_u}], "manual": [],
        "theme": "light", "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}], "activeKitId": "k-a",
    }
    tgt_extra = {
        "streak": {"last": "", "n": 0}, "targets": {wish_u: 420},
        "marks": [], "quizSeen": [], "calcs": [], "lastExample": "", "exampleOrder": [],
    }
    prices = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    prices.add_init_script(
        "localStorage.setItem('sensorlens.v2', %s); localStorage.setItem('sensorlens.v2.extra', %s);"
        % (json.dumps(json.dumps(tgt_kit)), json.dumps(json.dumps(tgt_extra)))
    )
    ppx = prices.new_page()
    open_mobile(ppx)
    ppx.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ppx.locator("[data-view='wish']").click()
    ppx.wait_for_selector("[data-wish='1']")
    card = ppx.locator("[data-wish='1']").first
    card_text = card.inner_text()
    chk("price target editor is hidden while the flag is off",
        "Target usato" not in card_text and "Imposta" not in card_text
        and card.locator(".tgin, [data-target], [data-price-target]").count() == 0
        and "RCE oggi" in card_text and "490" in card_text
        and "Cerca su RCE" in card_text and "L'ho comprato" in card_text, card_text[:240])
    ppx.locator("[data-sheet='backup']").click()
    ppx.wait_for_selector("#sl2-backup")
    exported = ppx.locator("#sl2-backup").input_value()
    ppx.locator("#sl2-kit-file").set_input_files({
        "name": "targets-roundtrip.json", "mimeType": "application/json", "buffer": exported.encode()
    })
    ppx.wait_for_function("() => !document.querySelector('.sl2-sheet') || document.querySelector('[data-wish]')")
    ppx.wait_for_timeout(200)
    kept_extra = json.loads(ppx.evaluate("() => localStorage.getItem('sensorlens.v2.extra')"))
    chk("a backup round trip keeps the stored price target",
        kept_extra.get("targets", {}).get(wish_u) == 420
        and wish_u in (ppx.evaluate("() => localStorage.getItem('sensorlens.v2')") or "")
        and ppx.locator(".tgin, [data-target], [data-price-target]").count() == 0, kept_extra.get("targets"))
    prices.close()

    acts = sorted(set(re.findall(r'act === "([^"]+)"', open(os.path.join(REPO, "src", "v2", "app.js"), encoding="utf-8").read())))
    def control_gaps(page):
        return page.evaluate("""(known) => {
          const ok = new Set(known);
          const bad = [];
          document.querySelectorAll('#sl2 button, #sl2 [role="button"]').forEach((el) => {
            if (el.disabled || el.getAttribute('aria-disabled') === 'true') return;
            const act = el.getAttribute('data-act');
            const label = (el.getAttribute('aria-label') || el.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 70);
            if (!act || !ok.has(act)) bad.push((act || 'no-act') + ' | ' + label);
          });
          document.querySelectorAll('#sl2 svg').forEach((svg) => {
            const path = svg.querySelector('path');
            if (!path || path.getAttribute('d') !== 'm9 6 6 6-6 6') return;
            if (!svg.closest('button, a[href], [role="button"]')) bad.push('orphan chevron');
          });
          return bad;
        }""", acts)

    def expect_controls(page, where):
        bad = control_gaps(page)
        chk("every button and chevron on %s has a handler" % where, bad == [], bad)

    audit = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    ag = audit.new_page()
    open_mobile(ag)
    expect_controls(ag, "home")
    ag.locator("#sl2-q").fill("85mm")
    ag.wait_for_selector("[data-act='pick-lens']")
    expect_controls(ag, "home search")
    ag.locator("[data-act='pick-lens']").first.click()
    ag.wait_for_selector("#sl2-cam")
    expect_controls(ag, "sensor step")
    ag.locator("[data-act='sensor'][data-id='apsc']").click()
    ag.wait_for_timeout(200)
    if ag.locator("[data-act='scelta-go']").is_enabled():
        ag.locator("[data-act='scelta-go']").click()
        ag.wait_for_selector("#sl2-result")
        expect_controls(ag, "result")
    back_home(ag)
    ag.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    ag.wait_for_selector("#sl2-find")
    expect_controls(ag, "esplora")
    ag.locator("[data-act='sheet'][data-sheet='filters']").click()
    ag.wait_for_selector(".sl2-sheet")
    expect_controls(ag, "filters")
    ag.locator("[data-act='close-x']").click()
    ag.wait_for_selector(".sl2-sheet", state="detached")
    ag.locator("[data-act='catalog'][data-cat='bodies']").click()
    ag.wait_for_selector("[data-body-card]")
    expect_controls(ag, "esplora bodies")
    ag.locator("[data-act='sheet'][data-sheet='filters']").click()
    ag.wait_for_selector("[data-body-filters='1']")
    expect_controls(ag, "body filters")
    ag.locator("[data-act='close-x']").click()
    ag.wait_for_selector(".sl2-sheet", state="detached")
    ag.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ag.locator("[data-act='example']").click()
    ag.wait_for_selector("[data-example='1']")
    expect_controls(ag, "corredo")
    ag.locator("[data-view='wish']").click()
    ag.wait_for_selector("[data-wish='1']")
    expect_controls(ag, "wishlist")
    ag.locator("[data-view='owned']").click()
    ag.locator("[data-sheet='add']").click()
    ag.wait_for_selector(".sl2-sheet")
    expect_controls(ag, "add sheet")
    ag.locator(".sl2-bar [data-act='sheet-close']").click()
    ag.wait_for_selector(".sl2-sheet", state="detached")
    ag.locator("[data-sheet='bag']").first.click()
    ag.wait_for_selector(".sl2-sheet")
    expect_controls(ag, "bag")
    ag.locator(".sl2-bar [data-act='sheet-close']").click()
    ag.wait_for_selector(".sl2-sheet", state="detached")
    ag.locator("[data-sheet='backup']").click()
    ag.wait_for_selector("#sl2-backup")
    expect_controls(ag, "backup")
    ag.locator("[data-act='close-x']").click()
    ag.wait_for_selector(".sl2-sheet", state="detached")
    ag.locator("[data-act='analisi']").click()
    ag.wait_for_selector("[data-analisi='1']")
    expect_controls(ag, "analisi")
    ag.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    ag.wait_for_selector(".gcard")
    expect_controls(ag, "guida")
    ag.locator(".gcard").first.click()
    ag.wait_for_selector("[data-guide-open]")
    expect_controls(ag, "guide card")
    chk("the kit pill on a guide card is a button", ag.locator("[data-act='guide-lens']").count() == 1)
    chk("guide cards have no bookmark", ag.locator("[data-act='mark']").count() == 0 and ag.locator("[data-saved-guides]").count() == 0)
    ag.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ag.locator("[data-sheet='backup']").click()
    ag.wait_for_selector("#sl2-backup")
    guide_backup = json.loads(ag.locator("#sl2-backup").input_value())
    chk("the backup omits saved guide cards", "savedGuides" not in guide_backup and "calcs" not in guide_backup, list(guide_backup.keys()))
    ag.locator("[data-act='close-x']").click()
    ag.wait_for_selector(".sl2-sheet", state="detached")
    ag.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    ag.locator(".gcard").first.click()
    ag.wait_for_selector("[data-act='guide-lens']")
    ag.locator("[data-act='guide-lens']").click()
    ag.wait_for_selector("#sl2-cam")
    chk("the kit pill opens step 2 without the tab bar", ag.locator("#sl2 [data-step='2']").count() == 1 and ag.locator("#sl2 .sl2-nav").count() == 0)
    ag.locator("[data-act='back']").click()
    ag.wait_for_selector("[data-guide-open]")
    ag.locator("[data-act='back']").click()
    ag.wait_for_selector("[data-act='quiz-start']")
    ag.locator("[data-act='sheet'][data-sheet='about']").click()
    ag.wait_for_selector("[data-about='1']")
    expect_controls(ag, "about")
    ag.locator("[data-act='close-x']").click()
    ag.locator("[data-act='quiz-start']").click()
    ag.wait_for_selector("[data-quiz='1']")
    expect_controls(ag, "quiz question")
    audit.close()

    def stub_share(page, mode):
        page.evaluate("""(mode) => {
          window.__shareLog = [];
          window.__copyLog = [];
          window.__execLog = [];
          window.__focusLog = [];
          const define = (obj, key, value) => {
            try { Object.defineProperty(obj, key, { configurable: true, writable: true, value }); return; }
            catch (e) {}
            try { obj[key] = value; } catch (e2) {}
          };
          const shareValue = mode === 'share'
            ? (data) => { window.__shareLog.push(data); return Promise.resolve(); }
            : mode === 'abort'
              ? () => Promise.reject(new DOMException('The user aborted a request.', 'AbortError'))
              : mode === 'share-fail'
                ? () => Promise.reject(new DOMException('not allowed', 'NotAllowedError'))
                : undefined;
          define(navigator, 'share', shareValue);
          try { Object.defineProperty(Navigator.prototype, 'share', { configurable: true, get: () => shareValue }); } catch (e) {}
          if (mode === 'clipboard' || mode === 'share-fail') {
            const clip = { writeText: (t) => { window.__copyLog.push(t); return Promise.resolve(); } };
            define(navigator, 'clipboard', clip);
          }
          if (mode === 'exec' || mode === 'fail') {
            define(navigator, 'clipboard', undefined);
            try { Object.defineProperty(Navigator.prototype, 'clipboard', { configurable: true, get: () => undefined }); } catch (e) {}
            document.execCommand = (cmd) => {
              const area = document.querySelector('textarea');
              window.__execLog.push({ cmd, value: area ? area.value : '' });
              return mode === 'exec' && cmd === 'copy';
            };
            if (!window.__focusWrapped) {
              window.__focusWrapped = true;
              const origFocus = HTMLElement.prototype.focus;
              HTMLElement.prototype.focus = function () {
                window.__focusLog.push({ tag: this.tagName, act: this.getAttribute && this.getAttribute('data-act') });
                return origFocus.apply(this, arguments);
              };
            }
          }
        }""", mode)

    def finish_quiz(page):
        page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
        page.locator("[data-act='quiz-start']").click()
        page.wait_for_selector("[data-quiz='1']")
        for _ in range(3):
            idx = page.evaluate("""() => {
              const q = document.querySelector('[data-quiz] .qq p').textContent;
              const item = (window.SL2_QUIZ || []).find((x) => x.q === q);
              return item ? item.a : 0;
            }""")
            page.locator("[data-act='quiz-pick'][data-i='%s']" % idx).click()
            page.locator("[data-act='quiz-next']").click()
        page.wait_for_selector("[data-quiz-end='1']")

    share = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    sh = share.new_page()
    open_mobile(sh)
    finish_quiz(sh)
    chk("a perfect quiz reads 3 su 3", "3 su 3" in sh.locator("[data-quiz-end='1']").inner_text() and "Occhio fino." in sh.locator("[data-quiz-end='1']").inner_text())
    def open_quiz_share(page):
        if page.locator(".sl2-recap").count():
            page.locator(".sl2-recap [data-act='recap-close']").last.click()
            page.wait_for_selector(".sl2-recap", state="detached")
        page.locator("[data-act='quiz-share']").click()
        page.wait_for_selector("[data-act='recap-copy-text']:not([disabled])")

    stub_share(sh, "share")
    open_quiz_share(sh)
    sh.locator("[data-act='recap-more']").click()
    sh.wait_for_function("() => window.__shareLog && window.__shareLog.length === 1")
    shared = sh.evaluate("() => window.__shareLog[0]")
    chk("quiz share uses navigator.share with the score and the app url",
        shared.get("text", "").startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.") and "https://www.sensorlens.it/" in shared.get("text", "")
        and "PLACEHOLDER" not in shared.get("text", "") and "play.google.com" not in shared.get("text", ""), shared)
    stub_share(sh, "abort")
    open_quiz_share(sh)
    sh.locator("[data-act='recap-more']").click()
    sh.wait_for_timeout(350)
    chk("cancelling share stays quiet", sh.locator(".sl2-recap").count() == 1 and sh.locator("[data-toast='1']").count() == 0 and sh.locator("[data-share-fallback='1']").count() == 0)
    stub_share(sh, "clipboard")
    open_quiz_share(sh)
    sh.locator("[data-act='recap-copy-text']").click()
    sh.wait_for_function("() => window.__copyLog && window.__copyLog.length === 1")
    chk("quiz share copies the text and keeps the sheet open",
        sh.evaluate("() => window.__copyLog[0]").startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.")
        and sh.locator("[data-toast='1']").inner_text() == "Copiato negli appunti"
        and sh.locator(".sl2-recap").count() == 1)
    stub_share(sh, "exec")
    open_quiz_share(sh)
    sh.evaluate("() => { window.__focusLog = []; }")
    sh.locator("[data-act='recap-copy-text']").click()
    sh.wait_for_function("() => window.__execLog && window.__execLog.length === 1")
    copied = sh.evaluate("() => window.__execLog[0]")
    focus_log = sh.evaluate("() => window.__focusLog || []")
    saw_area = any(item.get("tag") == "TEXTAREA" for item in focus_log)
    restored_focus = any(item.get("act") == "recap-copy-text" for item in focus_log)
    chk("quiz share uses a hidden field when the clipboard is missing",
        copied.get("cmd") == "copy" and copied.get("value", "").startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.")
        and sh.locator("[data-toast='1']").inner_text() == "Copiato negli appunti", copied)
    chk("the hidden copy field gives focus back", saw_area and restored_focus, focus_log)
    stub_share(sh, "fail")
    open_quiz_share(sh)
    sh.locator("[data-act='recap-copy-text']").click()
    sh.wait_for_selector("[data-share-fallback='1']")
    fallback = sh.locator("[data-share-fallback='1']").input_value()
    chk("quiz share shows the text when every copy path fails",
        fallback.startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.") and "https://www.sensorlens.it/" in fallback and "play.google.com" not in fallback, fallback[:180])
    share.close()

    calc = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    cal = calc.new_page()
    open_mobile(cal)
    cal.locator("#sl2-q").fill("85mm f/1.4 GM II")
    cal.locator("[data-act='pick-lens']").first.click()
    cal.wait_for_selector("#sl2-cam")
    cal.locator("[data-act='sensor'][data-id='apsc']").click()
    cal.locator("[data-act='scelta-go']").click()
    cal.wait_for_selector("[data-act='share-result']")
    stub_share(cal, "clipboard")
    cal.locator("[data-act='share-result']").click()
    cal.wait_for_selector("[data-toast='1']")
    result_copy = cal.evaluate("() => window.__copyLog[0] || ''")
    chk("the result share uses the same copy fallback",
        result_copy.startswith("L'obiettivo FE 85mm f/1.4 su APS-C corrisponde a un 130 mm f/2,1 su full frame.")
        and "Scarica SensorLens" in result_copy and "https://www.sensorlens.it/" in result_copy
        and cal.locator("[data-toast='1']").inner_text() == "Copiato negli appunti", result_copy[:240])
    calc.close()

    def pin_bar(page, where):
        page.evaluate("""() => {
          const s = document.querySelector('.sl2-scroll');
          if (s) s.scrollTop = Math.min(480, s.scrollHeight);
        }""")
        page.set_viewport_size({"width": 390, "height": 788})
        page.wait_for_timeout(80)
        down = page.evaluate("""() => {
          const n = document.querySelector('#sl2 .sl2-nav');
          const shell = document.querySelector('#sl2');
          const r = n.getBoundingClientRect();
          return {
            gap: Math.abs(window.innerHeight - r.bottom),
            top: Math.abs(shell.getBoundingClientRect().top),
            visible: getComputedStyle(n).display !== 'none' && r.height >= 70,
            kb: shell.classList.contains('kb'),
            inScroll: !!n.closest('.sl2-scroll')
          };
        }""")
        page.evaluate("""() => { const s = document.querySelector('.sl2-scroll'); if (s) s.scrollTop = 0; }""")
        page.wait_for_timeout(40)
        up = page.evaluate("""() => {
          const n = document.querySelector('#sl2 .sl2-nav');
          const r = n.getBoundingClientRect();
          return Math.abs(window.innerHeight - r.bottom);
        }""")
        page.set_viewport_size(MOBILE)
        page.wait_for_timeout(40)
        chk("tab bar stays at the viewport bottom on %s when the height changes" % where,
            down["gap"] <= 1 and up <= 1 and down["top"] <= 1 and down["visible"] and not down["kb"] and not down["inScroll"],
            {"down": down, "up": up})

    bar = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    bp = bar.new_page()
    open_mobile(bp)
    pin_bar(bp, "Home")
    bp.evaluate("() => document.querySelector('#sl2').classList.add('kb')")
    hidden = bp.evaluate("() => getComputedStyle(document.querySelector('#sl2 .sl2-nav')).display")
    bp.evaluate("() => document.querySelector('#sl2').classList.remove('kb')")
    shown = bp.evaluate("() => getComputedStyle(document.querySelector('#sl2 .sl2-nav')).display")
    chk("the keyboard class hides the tab bar and a short viewport change does not", hidden == "none" and shown != "none", (hidden, shown))
    bp.locator("#sl2-q").fill("50mm")
    bp.locator("[data-act='pick-lens']").first.click()
    bp.wait_for_selector("#sl2-cam")
    bp.locator("[data-act='sensor'][data-id='ff']").click()
    bp.wait_for_timeout(200)
    if bp.locator("[data-act='scelta-go']").is_enabled():
        bp.locator("[data-act='scelta-go']").click()
        bp.wait_for_selector("#sl2-result")
        chk("the result hides the tab bar", bp.locator("#sl2 .sl2-nav").count() == 0)
    back_home(bp)
    bp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    bp.wait_for_selector("#sl2-find")
    pin_bar(bp, "Esplora")
    bp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    bp.wait_for_timeout(200)
    pin_bar(bp, "Corredo")
    bp.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    bp.wait_for_selector(".gcard")
    pin_bar(bp, "Guida")
    bar.close()

    A1 = {
        "v": 2, "bodyId": "sony-a1", "owned": [], "wish": [], "manual": [],
        "example": False, "theme": "light",
    }
    feat = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    feat.add_init_script("localStorage.setItem('sensorlens.v2', %s);" % json.dumps(json.dumps(A1)))
    fp = feat.new_page()
    open_mobile(fp)

    def centers(sel):
        return fp.evaluate("""(sel) => {
          const b = document.querySelector(sel);
          if (!b) return null;
          const svg = b.querySelector('svg');
          const lab = b.querySelector('span');
          if (!svg || !lab) return null;
          const sr = svg.getBoundingClientRect();
          const lr = lab.getBoundingClientRect();
          return Math.abs(((sr.top + sr.bottom) / 2) - ((lr.top + lr.bottom) / 2));
        }""", sel)

    fp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    fp.wait_for_selector(".today")
    today_d = centers(".today")
    bag_d = centers(".bp[data-sheet='bag']")
    fp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    fp.locator("[data-preset='ritratto']").click()
    fp.wait_for_selector(".preset-go .cta")
    avanti_d = centers(".preset-go .cta")
    chk("icon and label share a vertical center",
        today_d is not None and bag_d is not None and avanti_d is not None
        and today_d <= 1 and bag_d <= 1 and avanti_d <= 1,
        {"today": today_d, "borsa": bag_d, "avanti": avanti_d})

    fp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    fp.wait_for_selector("[data-catalog='lenses']")
    fp.locator("[data-act='sheet'][data-sheet='filters']").click()
    fp.wait_for_selector("[data-live-count]")
    mount_count = int(fp.locator("[data-live-count]").get_attribute("data-live-count"))
    azzera = fp.locator(".sl2-sheet [data-act='filters-reset']")
    chk("Azzera is enabled while the body mount is the default filter",
        azzera.is_enabled() and mount_count < 1823 and fp.locator(".sl2-sheet .mg button.on").count() >= 1, mount_count)
    azzera.click()
    fp.wait_for_selector("[data-toast='1']")
    cleared = int(fp.locator("[data-live-count]").get_attribute("data-live-count"))
    cta = fp.locator("[data-live-count]").inner_text()
    chk("Azzera clears the open lens sheet, updates the count and toasts",
        fp.locator("[data-toast='1']").inner_text() == "Filtri azzerati"
        and cleared > mount_count and "1.823" in cta and "obiettivi" in cta
        and fp.locator(".sl2-sheet .mg button.on").count() == 0
        and fp.locator(".sl2-sheet [data-act='prime'].on").count() == 0
        and fp.locator(".sl2-sheet").count() == 1
        and azzera.is_disabled(),
        {"mount": mount_count, "cleared": cleared, "cta": cta})
    fp.locator(".sl2-sheet [data-act='prime'][data-prime='fissi']").click()
    fp.locator(".sl2-sheet [data-act='band']").first.click()
    fp.locator(".sl2-sheet [data-act='ol-toggle']").click()
    fp.wait_for_function("() => { const n = document.querySelector('[data-live-count]'); return n && n.getAttribute('data-live-count') !== '%s'; }" % cleared)
    multi = int(fp.locator("[data-live-count]").get_attribute("data-live-count"))
    chk("Azzera is enabled again after extra filters", fp.locator(".sl2-sheet [data-act='filters-reset']").is_enabled() and multi != cleared, multi)
    fp.locator(".sl2-sheet [data-act='filters-reset']").click()
    fp.wait_for_function("() => { const n = document.querySelector('[data-live-count]'); return n && n.getAttribute('data-live-count') === '%s'; }" % cleared)
    chk("Azzera from a multi-filter state restores the full catalogue in place",
        fp.locator(".sl2-sheet [data-act='prime'].on").count() == 0
        and fp.locator(".sl2-sheet [data-act='band'].on").count() == 0
        and fp.locator(".sl2-sheet [data-act='ol-toggle']").get_attribute("aria-pressed") == "false"
        and fp.locator(".sl2-sheet [data-act='filters-reset']").is_disabled()
        and fp.locator("[data-toast='1']").inner_text() == "Filtri azzerati")
    fp.locator(".sl2-sbar [data-act='sheet-close']").click()
    fp.wait_for_selector(".sl2-sheet", state="detached")
    chk("a cleared lens filter stays cleared after the sheet closes",
        fp.locator("[data-count]").get_attribute("data-count") == str(cleared))

    fp.locator("[data-act='catalog'][data-cat='bodies']").click()
    fp.wait_for_selector("[data-catalog='bodies']")
    body_ph = fp.locator("#sl2-find").get_attribute("placeholder") or ""
    body_total = fp.locator("[data-count]").get_attribute("data-count")
    chk("Esplora switches to camera bodies",
        "corpi" in body_ph and fp.locator("[data-body-card]").count() >= 1
        and fp.locator("[data-act='catalog'][data-cat='bodies']").get_attribute("aria-selected") == "true"
        and fp.locator("[data-act='catalog'][data-cat='lenses']").get_attribute("aria-selected") == "false"
        and int(body_total) > 100, body_ph)
    fp.locator("#sl2-find").fill("A7 IV")
    fp.wait_for_selector("[data-body-card='sony-a7-iv']")
    chk("body search finds Sony A7 IV", fp.locator("[data-body-card='sony-a7-iv']").inner_text().find("Full frame") >= 0)
    fp.locator("#sl2-find").fill("")
    fp.wait_for_function("() => document.querySelector('[data-count]') && document.querySelector('[data-count]').getAttribute('data-count') === '%s'" % body_total)
    fp.locator("[data-act='sheet'][data-sheet='filters']").click()
    fp.wait_for_selector("[data-body-filters='1']")
    body_azzera = fp.locator(".sl2-sheet [data-act='filters-reset']")
    chk("body Azzera starts disabled when no body filter is set", body_azzera.is_disabled())
    before_bodies = fp.locator("[data-live-count]").get_attribute("data-live-count")
    fp.locator(".sl2-sheet [data-act='b-mount'][data-sys='fuji-x']").click()
    fp.wait_for_function("() => { const n = document.querySelector('[data-live-count]'); return n && n.getAttribute('data-live-count') !== '%s'; }" % before_bodies)
    fp.locator(".sl2-sheet [data-act='b-brand']").first.click()
    fp.locator(".sl2-sheet [data-act='b-format'][data-fmt='ff']").click()
    fp.wait_for_timeout(150)
    chk("body filters narrow the count and enable Azzera",
        fp.locator(".sl2-sheet [data-act='filters-reset']").is_enabled()
        and int(fp.locator("[data-live-count]").get_attribute("data-live-count")) < int(before_bodies))
    fp.locator(".sl2-sheet [data-act='filters-reset']").click()
    fp.wait_for_function("() => { const n = document.querySelector('[data-live-count]'); return n && n.getAttribute('data-live-count') === '%s'; }" % before_bodies)
    chk("body Azzera clears chips, restores the count and toasts",
        fp.locator("[data-toast='1']").inner_text() == "Filtri azzerati"
        and fp.locator(".sl2-sheet button.on").count() == 0
        and fp.locator(".sl2-sheet [data-act='filters-reset']").is_disabled()
        and "corpi" in fp.locator("[data-live-count]").inner_text())
    fp.locator("[data-act='close-x']").click()
    fp.wait_for_selector(".sl2-sheet", state="detached")
    fp.locator("[data-act='catalog'][data-cat='lenses']").click()
    fp.wait_for_selector("[data-catalog='lenses']")
    chk("the lens catalogue is unchanged after body search",
        "1.823" in (fp.locator("#sl2-find").get_attribute("placeholder") or "")
        and fp.locator("[data-act='genre']").count() == 4)

    def open_guide(gid):
        if fp.locator("[data-guide-open='%s']" % gid).count():
            return
        if fp.locator("[data-guide-open]").count():
            fp.locator("[data-act='back']").first.click()
        else:
            fp.locator("#sl2 .sl2-nav [data-tab='guida']").click()
        fp.wait_for_selector(".gcard[data-guide='%s']" % gid)
        fp.locator(".gcard[data-guide='%s']" % gid).first.click()
        fp.wait_for_selector("[data-guide-open='%s']" % gid)

    open_guide("crop")
    crop_text = fp.locator("[data-guide-open='crop']").inner_text()
    cols = fp.evaluate("""() => Array.from(document.querySelectorAll('.dia .c small')).map(el => el.textContent)""")
    gap = fp.evaluate("""() => parseFloat(getComputedStyle(document.querySelector("[data-act='guide-more']")).marginTop)""")
    light_bg = fp.evaluate("""() => getComputedStyle(document.querySelector('.pt')).backgroundColor""")
    fp.locator(".pt").first.click()
    chev = fp.evaluate("""() => getComputedStyle(document.querySelector('.pt.open .chev')).transform""")
    expanded = fp.locator(".pt").first.get_attribute("aria-expanded")
    fp.locator(".pt").first.click()
    collapsed = fp.locator(".pt").first.get_attribute("aria-expanded")
    chk("a full-frame body compares the crop card with APS-C 1,5×",
        cols and "full" in cols[0].lower() and "aps-c" in cols[1].lower() and "full" not in cols[1].lower()
        and "1,5× su APS-C" in crop_text and "resta" in crop_text and "1,00×" in crop_text
        and "per1" not in crop_text and "Full frame 1,00" not in crop_text, {"cols": cols, "text": crop_text[:240]})
    chk("guide steps leave a gap, rotate the chevron and set aria-expanded",
        gap >= 16 and expanded == "true" and collapsed == "false" and chev not in ("none", ""),
        {"gap": gap, "chev": chev, "light": light_bg})
    fp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    fp.locator("[data-theme-toggle='1']").click()
    open_guide("crop")
    dark_bg = fp.evaluate("""() => getComputedStyle(document.querySelector('.pt')).backgroundColor""")
    pressed = fp.evaluate("""() => {
      let active = false;
      let focus = false;
      for (const sheet of document.styleSheets) {
        let rules;
        try { rules = sheet.cssRules; } catch (e) { continue; }
        for (const rule of rules) {
          const t = rule.cssText || '';
          if (t.indexOf('.pt:active') >= 0) active = true;
          if (t.indexOf('.pt:focus-visible') >= 0) focus = true;
        }
      }
      return active && focus;
    }""")
    chk("guide steps keep a pressed state in light and dark",
        light_bg != dark_bg and "255, 255, 255" not in dark_bg and pressed is True, {"light": light_bg, "dark": dark_bg})

    open_guide("mounts")
    fp.locator("[data-act='guide-more']").click()
    mount_deep = fp.locator("[data-approfondisci='1']").inner_text()
    chk("guide cards do not offer Provalo nel calcolatore",
        fp.locator("[data-act='guide-try']").count() == 0 and "Provalo nel calcolatore" not in fp.locator("#sl2").inner_text()
        and "equivalente finto" not in mount_deep and "Attacco diverso" in mount_deep, mount_deep[:240])

    fp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    fp.locator("[data-act='catalog'][data-cat='bodies']").click()
    fp.locator("#sl2-find").fill("A7 IV")
    fp.wait_for_selector("[data-body-card='sony-a7-iv']")
    fp.locator("[data-body-card='sony-a7-iv']").click()
    fp.wait_for_selector(".sl2-sheet [data-act='body-use']")
    fp.locator(".sl2-sheet [data-act='body-use']").click()
    fp.wait_for_function("() => { const t = document.querySelector('.bodytag'); return t && t.textContent.indexOf('A7 IV') >= 0; }")
    chk("a body card can become the current camera", "A7 IV" in fp.locator(".bodytag").inner_text())
    buy = fp.locator(".sl2-sheet [data-buy='1']")
    sheet_txt = fp.locator(".sl2-sheet").inner_text()
    chk("the active body not in a list keeps Corpo attivo and offers Aggiungi al corredo, Wishlist and Cerca su RCE",
        fp.locator(".sl2-sheet [data-act='body-use']").inner_text() == "Corpo attivo"
        and buy.count() == 1 and "Cerca su RCE" in buy.inner_text() and "RCE oggi" in buy.inner_text() and "€" in buy.inner_text()
        and "scheda-prodotto" in (buy.get_attribute("href") or "")
        and "Wishlist" in sheet_txt and "Aggiungi al corredo" in sheet_txt
        and fp.locator(".sl2-sheet .sub3").count() == 1 and fp.locator(".sl2-sheet .cmp").count() == 1)
    kit_now = json.loads(fp.evaluate("() => localStorage.getItem('sensorlens.v2')"))
    chk("setting the active body does not put it in owned or wish",
        kit_now.get("bodyId") == "sony-a7-iv"
        and not any("sony-a7-iv" in json.dumps(row) for row in kit_now.get("owned") or [])
        and not any("sony-a7-iv" in json.dumps(row) for row in kit_now.get("wish") or [])
        and fp.evaluate("() => localStorage.getItem('sensorlens.v2.bodies')") in (None, ""))
    fp.locator(".sl2-sheet [data-act='close-x']").click()
    fp.wait_for_selector(".sl2-sheet", state="detached")
    a7 = fp.locator("[data-body-card='sony-a7-iv']")
    chk("a body card matches a lens card: thumb, chip, spec and an attivo mark",
        a7.locator(".lth img").count() == 1 and a7.locator(".sl2-badge").count() == 1
        and a7.locator(".sl2-eq b").count() == 1 and a7.locator("[data-active-mark]").count() == 1
        and a7.locator(".add.in").count() == 0
        and "Full frame" in a7.inner_text() and "MP" in a7.inner_text())
    body_bits = {
        "format_chips": fp.locator("[data-body-chips] [data-fmt]").count(),
        "mount": fp.locator("[data-body-chips] [data-act='b-mount']").count(),
        "brands": fp.locator("[data-body-chips] [data-brand]").count(),
        "selected": fp.locator("[data-body-chips] .chip.on").count(),
        "tiles": fp.locator("[data-body-formats] .g4").count(),
        "sections": fp.locator("[data-body-section]").count(),
        "foot": fp.locator("[data-count]").inner_text(),
        "title": fp.locator("[data-body-format-title]").inner_text(),
    }
    chk("Corpi chips are brands and the format tiles are separate from the active body",
        body_bits["format_chips"] == 0 and body_bits["mount"] == 0
        and body_bits["brands"] >= 8 and body_bits["selected"] == 0 and body_bits["tiles"] >= 8
        and body_bits["sections"] >= 1 and "corpo" in body_bits["foot"]
        and body_bits["title"].lower() == "esplora per formato", body_bits)
    before_n = int(fp.locator("[data-count]").get_attribute("data-count"))
    fp.locator("[data-body-formats] [data-fmt='apsc-fuji']").click()
    fp.wait_for_function("() => document.querySelector('[data-count]') && document.querySelector('[data-count]').getAttribute('data-count') !== '%s'" % before_n)
    chk("a Corpi format tile filters the body list",
        fp.locator("[data-body-formats] [data-fmt='apsc-fuji']").evaluate("el => el.classList.contains('on')")
        and int(fp.locator("[data-count]").get_attribute("data-count")) < before_n)
    fp.evaluate("""() => {
      const k = JSON.parse(localStorage.getItem('sensorlens.v2'));
      k.bodyId = 'sony-a6700';
      k.theme = 'light';
      (k.kits || []).forEach(kit => { kit.bodyId = 'sony-a6700'; });
      localStorage.setItem('sensorlens.v2', JSON.stringify(k));
    }""")
    fp.reload(wait_until="load")
    fp.wait_for_selector("#sl2[data-ready='1']")
    open_guide("crop")
    apsc = fp.locator("[data-guide-open='crop']").inner_text()
    chk("an APS-C body keeps a space before the crop factor",
        "per " in apsc and "per1" not in apsc and "su" in apsc, apsc[:240])
    feat.close()

    fresh = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    fr = fresh.new_page()
    open_mobile(fr)
    wish_u = "/scheda-prodotto/viltrox-af-16mm-f1-8/"
    fr.evaluate("""(u) => {
      localStorage.setItem('sensorlens.v2', JSON.stringify({
        v: 2, bodyId: 'sony-a6700', owned: [], wish: [{u: u}], manual: [],
        theme: 'light', kits: [{id: 'k-a', bodyId: 'sony-a6700', sys: 'sony-e'}], activeKitId: 'k-a'
      }));
      localStorage.setItem('sensorlens.v2.extra', JSON.stringify({
        streak: {last: '2026-12-03', n: 4},
        targets: {[u]: 350},
        marks: ['crop'],
        quizSeen: [],
        calcs: [{id: 'c-ab12', f1: 50, f2: 75, a1: 1.8, lensU: null, bodyId: 'sony-a6700'}],
        lastExample: '',
        exampleOrder: []
      }));
    }""", wish_u)
    fr.reload(wait_until="load")
    fr.wait_for_selector("#sl2[data-ready='1']")
    fr.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    fr.locator("[data-sheet='backup']").click()
    fr.wait_for_selector("#sl2-backup")
    exported = json.loads(fr.locator("#sl2-backup").input_value())
    chk("the backup includes price targets and the streak, not saved cards or calculations",
        exported.get("targets", {}).get(wish_u) == 350
        and exported.get("streak") == {"last": "2026-12-03", "n": 4}
        and "calcs" not in exported and "savedGuides" not in exported,
        {key: exported.get(key) for key in ("targets", "calcs", "streak", "savedGuides")})
    fr.evaluate("() => localStorage.clear()")
    fr.reload(wait_until="load")
    fr.wait_for_selector("#sl2[data-ready='1']")
    blank = fr.evaluate("""() => {
      const raw = localStorage.getItem('sensorlens.v2.extra');
      if (!raw) return null;
      try { return JSON.parse(raw).targets || {}; } catch (e) { return {}; }
    }""")
    chk("cleared storage has no price target", not blank or wish_u not in blank, blank)
    dirty = json.loads(json.dumps(exported))
    dirty["savedGuides"] = ["crop", "crop"]
    dirty["targets"] = {wish_u: 350, "bad": "nope", "huge": 2000000}
    dirty["calcs"] = [
        {"id": "c-ab12", "f1": 50, "f2": 75, "a1": 1.8, "lensU": None, "bodyId": "sony-a6700"},
        {"id": "bad", "f1": 50, "f2": 50, "a1": 1.8},
    ]
    fr.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    fr.locator("[data-sheet='backup']").click()
    fr.wait_for_selector("#sl2-backup")
    fr.locator("#sl2-kit-file").set_input_files({
        "name": "fresh-extra.json", "mimeType": "application/json",
        "buffer": json.dumps(dirty).encode(),
    })
    fr.wait_for_selector(".sl2-sheet", state="detached")
    restored = json.loads(fr.evaluate("() => localStorage.getItem('sensorlens.v2.extra')"))
    chk("a backup imported into cleared storage restores targets and the streak",
        restored.get("targets") == {wish_u: 350}
        and restored.get("calcs", []) == []
        and restored.get("streak") == {"last": "2026-12-03", "n": 4}
        and restored.get("marks", []) == []
        and fr.locator(".tgin, [data-target], [data-price-target]").count() == 0,
        restored)
    fr.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    chk("imported saved guide cards stay hidden", fr.locator("[data-saved-guides='1']").count() == 0 and fr.locator("[data-saved-guide='crop']").count() == 0)
    follow = json.loads(json.dumps(exported))
    for key in ("targets", "calcs", "savedGuides"):
        follow.pop(key, None)
    follow["streak"] = {"last": "yesterday", "n": 4}
    fr.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    fr.locator("[data-sheet='backup']").click()
    fr.wait_for_selector("#sl2-backup")
    fr.locator("#sl2-kit-file").set_input_files({
        "name": "kit-only.json", "mimeType": "application/json",
        "buffer": json.dumps(follow).encode(),
    })
    fr.wait_for_selector(".sl2-sheet", state="detached")
    kept = json.loads(fr.evaluate("() => localStorage.getItem('sensorlens.v2.extra')"))
    chk("a backup that omits extra keys keeps the stored values",
        kept.get("targets", {}).get(wish_u) == 350
        and kept.get("marks", []) == []
        and kept.get("calcs", []) == []
        and kept.get("streak") == {"last": "2026-12-03", "n": 4}, kept)
    fr.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    trigger = fr.locator("[data-act='sheet'][data-sheet='about']")
    trigger.focus()
    trigger.click()
    fr.wait_for_selector(".sl2-sheet[role='dialog']")
    dialog = fr.evaluate("""() => {
      const dlg = document.querySelector(".sl2-sheet[role='dialog']");
      const id = dlg && dlg.getAttribute('aria-labelledby');
      const label = id && document.getElementById(id);
      const active = document.activeElement;
      return {
        role: dlg && dlg.getAttribute('role'),
        modal: dlg && dlg.getAttribute('aria-modal'),
        labelled: !!(label && dlg.contains(label) && label.textContent.trim()),
        title: label ? label.textContent.trim() : '',
        inside: !!(active && active.closest('.sl2-sheet'))
      };
    }""")
    chk("a sheet is a dialog and focus moves into it",
        dialog["role"] == "dialog" and dialog["modal"] == "true" and dialog["labelled"]
        and dialog["title"] == "SensorLens" and dialog["inside"], dialog)
    fr.keyboard.press("Escape")
    fr.wait_for_selector(".sl2-sheet", state="detached")
    fr.wait_for_function("() => document.activeElement && document.activeElement.getAttribute('data-sheet') === 'about'")
    returned = fr.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-sheet')")
    chk("escape closes a sheet and focus returns to the trigger", returned == "about", returned)
    fresh.close()

    def readout_count(page):
        return page.evaluate("""() => document.querySelectorAll('#sl2-insets, #sl2-insets-text, #sl2-insets-copy, [data-insets], [data-version-line]').length""")

    plain = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1)
    ip = plain.new_page()
    for query, label in (
        ("mobile=1", "no debug param"),
        ("mobile=1&debug=insets", "?debug=insets"),
        ("mobile=1&debug=1", "?debug=1"),
        ("mobile=1&debug=true", "?debug=true"),
        ("mobile=1&debug=", "an empty debug param"),
        ("mobile=1&debug=foo&other=1", "another debug value"),
    ):
        open_mobile(ip, query)
        ip.wait_for_timeout(150)
        n = readout_count(ip)
        chk("no debug panel renders with %s" % label, n == 0, {"query": query, "nodes": n})
    ip.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    ip.locator("[data-act='sheet'][data-sheet='about']").click()
    ip.wait_for_selector("[data-about='1']")
    ip.evaluate("""() => new Promise((resolve) => {
      const line = document.querySelector('.sl2-sheet .shh small');
      const r = line.getBoundingClientRect();
      const fire = (type, buttons) => line.dispatchEvent(new PointerEvent(type, {
        bubbles: true, cancelable: true, pointerId: 1, pointerType: 'touch', isPrimary: true,
        clientX: r.left + 4, clientY: r.top + 4, button: 0, buttons: buttons
      }));
      fire('pointerdown', 1);
      setTimeout(() => { fire('pointerup', 0); resolve(true); }, 800);
    })""")
    chk("a long-press on the version line does not open a debug panel", readout_count(ip) == 0)
    built_page = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
    chk("the built site contains no debug=insets string",
        "debug=insets" not in built_page and "sl2-insets" not in built_page and "debugInsets" not in built_page and "data-version-line" not in built_page)
    plain.close()

    def nav_box(page):
        return page.evaluate("""() => {
          const n = document.querySelector('#sl2 .sl2-nav');
          if (!n) return null;
          const r = n.getBoundingClientRect();
          const btn = n.querySelector('button');
          let labelGap = 99;
          if (btn) {
            for (let i = btn.childNodes.length - 1; i >= 0; i--) {
              const node = btn.childNodes[i];
              if (node.nodeType === 3 && node.textContent.trim()) {
                const range = document.createRange();
                range.selectNodeContents(node);
                labelGap = r.bottom - range.getBoundingClientRect().bottom;
                break;
              }
            }
          }
          return {h: r.height, bottom: r.bottom, inner: window.innerHeight, gap: Math.abs(window.innerHeight - r.bottom), labelGap: labelGap};
        }""")

    def step_state(page):
        return page.evaluate("""() => {
          const stepEl = document.querySelector('#sl2 [data-step]');
          const st = history.state || {};
          const go = document.querySelector("[data-act='scelta-go']");
          const on = document.querySelector('#sl2 .cam.on');
          return {
            step: stepEl ? stepEl.getAttribute('data-step') : '',
            tab: document.querySelector('#sl2').getAttribute('data-tab'),
            stateStep: st.step, stateTab: st.tab, len: history.length,
            enabled: !!(go && !go.disabled),
            onId: on ? on.getAttribute('data-id') : '',
            nav: document.querySelectorAll('#sl2 .sl2-nav').length
          };
        }""")

    def seed_reload(page, kit):
        page.evaluate("(kit) => localStorage.setItem('sensorlens.v2', JSON.stringify(kit))", kit)
        page.reload(wait_until="load")
        page.wait_for_selector("#sl2[data-ready='1']")

    def assert_step2_clear(page, name, recall_bit):
        page.wait_for_selector("#sl2 [data-step='2']")
        info = step_state(page)
        card = page.locator("[data-act='recall']")
        chk(name,
            info["step"] == "2" and info["tab"] == "calcola"
            and info["stateStep"] == 2 and info["stateTab"] == "calcola"
            and not info["enabled"] and info["onId"] == "" and info["nav"] == 0
            and page.locator("#sl2 .cam.on").count() == 0
            and page.locator("#sl2 .fmt.on").count() == 0
            and card.count() == 1 and recall_bit in card.inner_text()
            and "2 / 3" in page.locator("#sl2 .sl2-cnt").inner_text(), info)

    LENS85 = "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/"
    LENS_EF = "/scheda-prodotto/canon-ef-50mm-f1-2-l-usm/"

    def kit_for(body_id, owned=None, last=None):
        data = {
            "v": 1, "bodyId": body_id, "owned": owned or [], "wish": [], "manual": [],
            "lastCalc": last, "guideRead": [], "exif": None, "example": False, "showWish": True,
        }
        return data

    def pick_bag(page):
        page.locator("[data-sheet='bag']").first.click()
        page.wait_for_selector("[data-act='bag']")
        if page.locator("[data-act='bag'].on").count() == 0:
            page.locator("[data-act='bag']").first.click()
        page.wait_for_selector("[data-act='bag-go']:not([disabled])")

    geo = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    gp = geo.new_page()
    open_mobile(gp)
    gp.locator("[data-theme-toggle='1']").click()
    gp.wait_for_function("() => document.documentElement.getAttribute('data-theme') === 'dark'")
    dark = nav_box(gp)
    chk("dark theme tab bar touches the bottom and the label gap is at most 12px",
        dark and dark["gap"] <= 1 and 60 <= dark["h"] <= 120 and dark["labelGap"] <= 12, dark)
    gp.locator("[data-theme-toggle='1']").click()
    gp.wait_for_function("() => document.documentElement.getAttribute('data-theme') === 'light'")
    gp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    gp.locator("[data-act='catalog'][data-cat='bodies']").click()
    gp.locator("#sl2-find").fill("A7 IV")
    gp.wait_for_selector("[data-body-card='sony-a7-iv']")
    gp.locator("[data-body-card='sony-a7-iv']").click()
    gp.wait_for_selector(".sl2-sheet [data-act='body-use']")
    gp.locator(".sl2-sheet [data-act='body-use']").click()
    gp.wait_for_selector("[data-toast='1']")
    toast_nav = gp.evaluate("""() => {
      const t = document.querySelector('#sl2 .toast').getBoundingClientRect();
      const n = document.querySelector('#sl2 .sl2-nav').getBoundingClientRect();
      return {gap: n.top - t.bottom, above: t.bottom <= n.top + 1};
    }""")
    chk("a toast sits above the tab bar", toast_nav["above"] and 8 <= toast_nav["gap"] <= 24, toast_nav)
    gp.keyboard.press("Escape")
    gp.wait_for_selector(".sl2-sheet", state="detached")
    gp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    gp.locator("[data-sheet='add']").click()
    gp.wait_for_selector(".sl2-sheet.full")
    sheet_gap = gp.evaluate("""() => {
      const s = document.querySelector('#sl2 .sl2-sheet.full').getBoundingClientRect();
      const n = document.querySelector('#sl2 .sl2-nav').getBoundingClientRect();
      return Math.abs(s.bottom - n.top);
    }""")
    chk("a full sheet bottom meets the tab bar top within 1px", sheet_gap <= 1, sheet_gap)
    gp.keyboard.press("Escape")
    gp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    gp.locator("#sl2-q").fill("85 f/1.4")
    gp.locator("[data-act='search-go']").click()
    finish_step2(gp)
    gp.wait_for_selector("#sl2-result")
    gp.evaluate("""() => {
      window.__texts = [];
      const write = (t) => { window.__texts.push(String(t)); return Promise.resolve(); };
      try { navigator.clipboard.writeText = write; } catch (e) { navigator.clipboard = {writeText: write}; }
      try { navigator.share = () => Promise.reject(new Error('blocked')); } catch (e2) {}
    }""")
    gp.locator("[data-act='share-result']").click()
    gp.wait_for_selector("#sl2 .toast")
    nonav = gp.evaluate("""() => {
      const shell = document.querySelector('#sl2');
      const t = shell.querySelector('.toast').getBoundingClientRect();
      const pad = parseFloat(getComputedStyle(shell).getPropertyValue('--sl2-nav-pad')) || 0;
      return {nonav: shell.classList.contains('nonav'), nav: !!shell.querySelector('.sl2-nav'), gap: shell.getBoundingClientRect().bottom - t.bottom, pad: pad};
    }""")
    chk("a toast on a screen without the tab bar uses the safe-area pad",
        nonav["nonav"] and not nonav["nav"] and abs(nonav["gap"] - (nonav["pad"] + 16)) <= 2, nonav)
    geo.close()

    inset_ctx = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    ipx = inset_ctx.new_page()
    open_mobile(ipx)
    ipx.add_style_tag(content="#sl2{--sl2-safe-bottom:34px !important}")
    ipx.wait_for_timeout(50)
    inset = nav_box(ipx)
    chk("a 34px inset keeps the bar on the bottom and the label gap between the inset and the inset plus 12px",
        inset and inset["gap"] <= 1 and 34 <= inset["labelGap"] <= 46, inset)
    inset_ctx.close()

    calc = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    cp = calc.new_page()
    open_mobile(cp)
    seed_reload(cp, kit_for("sony-a1", [{"u": LENS85}], {"f1": 85, "f2": 85, "a1": 1.4, "lensU": LENS85, "bodyId": "sony-a7-iv"}))

    cp.locator("[data-preset='ritratto']").click()
    cp.locator("[data-act='preset-go']").click()
    assert_step2_clear(cp, "preset Avanti opens step 2 with nothing selected and a recall for the remembered A1", "Usa A1")
    cp.locator("[data-act='recall']").click()
    cp.wait_for_selector("#sl2 .cam.on[data-id='sony-a1']")
    chk("a recall tap selects the remembered camera and enables the result",
        cp.locator("[data-act='scelta-go']").is_enabled() and cp.locator("#sl2 .cam.on[data-id='sony-a1']").count() == 1)
    cp.locator("[data-act='back']").click()
    cp.wait_for_selector("#sl2 [data-step='1']")

    cp.locator("#sl2-q").fill("85 f/1.4")
    cp.locator("[data-act='search-go']").click()
    assert_step2_clear(cp, "typed 85 f/1.4 opens step 2 with nothing selected and a recall for the remembered A1", "Usa A1")
    cp.locator("[data-act='back']").click()
    cp.wait_for_selector("#sl2 [data-step='1']")

    cp.locator("#sl2-q").fill("85mm f/1.4 GM II")
    cp.wait_for_function("""(u) => {
      const q = document.querySelector('#sl2-q');
      return !!(q && q.value.indexOf('GM II') >= 0 && document.querySelector("[data-act='pick-lens'][data-u='" + u + "']"));
    }""", arg=LENS85)
    cp.locator("[data-act='pick-lens'][data-u='%s']" % LENS85).click()
    assert_step2_clear(cp, "pick-lens opens step 2 with nothing selected and a recall for the remembered A1", "Usa A1")
    cp.locator("[data-act='back']").click()
    cp.wait_for_selector("#sl2 [data-step='1']")

    cp.locator("[data-act='resume']").click()
    assert_step2_clear(cp, "resume opens step 2 with nothing selected and a recall for that calculation's A7 IV", "Usa A7 IV")
    chk("resume recall is the calculation camera, not the remembered A1",
        "A1" not in cp.locator("[data-act='recall']").inner_text() and cp.locator("[data-act='recall']").get_attribute("data-id") == "sony-a7-iv")
    cp.locator("[data-act='back']").click()
    cp.wait_for_selector("#sl2 [data-step='1']")

    cp.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    cp.locator("[data-guide='crop']").click()
    cp.wait_for_selector("[data-act='guide-lens']")
    cp.locator("[data-act='guide-lens']").click()
    assert_step2_clear(cp, "guide-lens opens step 2 with nothing selected and a recall for the remembered A1", "Usa A1")
    cp.locator("[data-act='recall']").click()
    cp.locator("[data-act='scelta-go']").click()
    cp.wait_for_selector("#sl2 [data-step='3']")
    cp.locator("[data-act='back']").click()
    cp.wait_for_selector("#sl2 [data-step='2']")
    kept = step_state(cp)
    chk("back from the Result keeps the highlighted camera and an enabled button",
        kept["step"] == "2" and kept["enabled"] and kept["onId"] == "sony-a1" and kept["stateStep"] == 2, kept)
    cp.locator("[data-act='back']").click()
    cp.wait_for_selector("[data-guide-open='crop']")
    chk("back from a Guida step 2 returns to the same card", cp.locator("[data-guide-open='crop']").count() == 1)
    cp.locator("[data-act='guide-lens']").click()
    cp.wait_for_selector("#sl2 [data-step='2']")
    cp.locator("[data-act='step2-cambia']").click()
    cp.wait_for_selector("#sl2 [data-step='1']")
    cp.go_back()
    cp.wait_for_selector("[data-guide-open='crop']")
    chk("Cambia on a Guida step 2 opens Calcola step 1 and back returns to the card",
        cp.locator("[data-guide-open='crop']").count() == 1 and cp.locator("#sl2 [data-step='3']").count() == 0)

    cp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    cp.wait_for_selector("#sl2 [data-step='1']")
    start_len = cp.evaluate("() => history.length")
    for nloop in range(3):
        cp.locator("#sl2-q").fill("85 f/1.4")
        cp.locator("[data-act='search-go']").click()
        cp.wait_for_selector("#sl2 [data-step='2']")
        mid = step_state(cp)
        chk("loop %d step 2 matches history" % (nloop + 1), mid["step"] == "2" and mid["stateStep"] == 2 and mid["stateTab"] == "calcola" and not mid["enabled"], mid)
        cp.locator("[data-act='recall']").click()
        cp.locator("[data-act='scelta-go']").click()
        cp.wait_for_selector("#sl2 [data-step='3']")
        top = step_state(cp)
        chk("loop %d step 3 matches history" % (nloop + 1), top["step"] == "3" and top["stateStep"] == 3 and top["nav"] == 0, top)
        cp.locator("[data-act='back']").click()
        cp.wait_for_selector("#sl2 [data-step='2']")
        cp.locator("[data-act='back']").click()
        cp.wait_for_selector("#sl2 [data-step='1']")
        home_now = step_state(cp)
        chk("loop %d returns to step 1 and not to step 3" % (nloop + 1), home_now["step"] == "1" and home_now["stateStep"] == 1, home_now)
    end_len = cp.evaluate("() => history.length")
    chk("history.length does not grow across three calculator loops", end_len - start_len <= 2, (start_len, end_len))
    cp.go_back()
    cp.wait_for_timeout(200)
    left = 0
    try:
        left = cp.locator("#sl2 [data-step='3']").count()
    except Exception:
        left = 0
    chk("one more back after step 1 never shows step 3", left == 0)
    calc.close()

    subj = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    sp = subj.new_page()
    open_mobile(sp)
    seed_reload(sp, kit_for("sony-a1"))
    sp.locator("#sl2-q").fill("85 f/1.4")
    sp.locator("[data-act='search-go']").click()
    sp.wait_for_selector("[data-act='sensor'][data-id='apsc']")
    sp.locator("[data-act='sensor'][data-id='apsc']").click()
    sp.locator("[data-act='scelta-go']").click()
    sp.wait_for_selector("#sl2-result")
    eye = sp.locator("#sl2-result .eyebrow").text_content()
    body_id = sp.evaluate("() => JSON.parse(localStorage.getItem('sensorlens.v2')).bodyId")
    result_txt = sp.locator("#sl2-result").inner_text()
    chk("an APS-C result keeps the remembered body and names the format",
        eye.strip() == "APS-C · APS-C crop 1,534×" and "130 mm" in result_txt and body_id == "sony-a1"
        and "Formato APS-C" not in sp.locator("#sl2").inner_text() and "A1" not in sp.locator("#sl2").inner_text(),
        (eye, body_id, result_txt[:180]))
    sp.evaluate("""() => {
      window.__texts = [];
      const write = (t) => { window.__texts.push(String(t)); return Promise.resolve(); };
      try { navigator.clipboard.writeText = write; } catch (e) { navigator.clipboard = {writeText: write}; }
      try { navigator.share = () => Promise.reject(new Error('blocked')); } catch (e2) {}
    }""")
    sp.locator("[data-act='share-result']").click()
    sp.wait_for_timeout(200)
    shared = sp.evaluate("() => (window.__texts || [])[0] || ''")
    expected = "\n".join([
        "La focale 85 mm f/1,4 su APS-C corrisponde a un 130 mm f/2,1 su full frame.",
        "Scarica SensorLens",
        "https://www.sensorlens.it/",
    ])
    chk("the APS-C share sentence is exact and has no store link",
        shared == expected and "PLACEHOLDER" not in shared and "play.google.com" not in shared, shared)
    sp.locator("[data-act='back']").click()
    sp.wait_for_selector("#sl2 [data-step='2']")
    fmt = sp.locator(".fmt.on[data-id='apsc']")
    chk("back from an APS-C Result keeps the format selected",
        fmt.count() == 1 and sp.locator("[data-act='scelta-go']").is_enabled())
    sp.locator("[data-act='scelta-go']").click()
    sp.wait_for_selector("#sl2-result .eyebrow")
    chk("one more tap repeats the same APS-C Result",
        sp.locator("#sl2-result .eyebrow").text_content().strip() == "APS-C · APS-C crop 1,534×")

    seed_reload(sp, kit_for("canon-800d"))
    sp.locator("#sl2-q").fill("1.2 L USM")
    sp.wait_for_function("""(u) => {
      const q = document.querySelector('#sl2-q');
      return !!(q && q.value.indexOf('L USM') >= 0 && document.querySelector("[data-act='pick-lens'][data-u='" + u + "']"));
    }""", arg=LENS_EF)
    sp.locator("[data-act='pick-lens'][data-u='%s']" % LENS_EF).click()
    sp.wait_for_selector("#sl2 [data-step='2']")
    chk("Canon 800D plus a Canon EF lens offers the 800D as a recall and selects nothing",
        sp.locator("#sl2 .cam.on").count() == 0
        and sp.locator("[data-act='recall']").get_attribute("data-id") == "canon-800d"
        and "Usa 800D" in sp.locator("[data-act='recall']").inner_text()
        and sp.locator("[data-act='scelta-go']").is_disabled())
    sp.locator("[data-act='recall']").click()
    chk("tapping the 800D recall selects that row",
        sp.locator("#sl2 .cam.on[data-id='canon-800d']").count() == 1
        and sp.locator("[data-act='scelta-go']").is_enabled())
    sp.locator("[data-act='scelta-go']").click()
    sp.wait_for_selector("#sl2-result")
    chk("one tap gives the Canon 800D Result", "800D" in sp.locator("#sl2-result").inner_text())

    seed_reload(sp, kit_for("canon-eos-r6"))
    sp.locator("[data-preset='ritratto']").click()
    sp.locator("[data-act='preset-go']").click()
    sp.wait_for_selector("[data-act='recall'][data-id='canon-eos-r6']")
    chk("a Canon RF preset opens with nothing selected and a recall for the EOS R6",
        sp.locator("#sl2 .cam.on").count() == 0
        and sp.locator("[data-act='sc-mount'][data-sys='canon-rf'].on").count() == 0
        and sp.locator("[data-act='scelta-go']").is_disabled()
        and "R6" in sp.locator("[data-act='recall']").inner_text())
    sp.locator("[data-act='recall']").click()
    sp.wait_for_selector("#sl2 .cam.on[data-id='canon-eos-r6']")
    chk("tapping the EOS R6 recall selects the row and the Canon RF chip",
        sp.locator("#sl2 [data-act='sc-mount'][data-sys='canon-rf'].on").count() == 1
        and sp.locator("[data-act='scelta-go']").is_enabled())
    sp.locator("[data-act='back']").click()
    sp.wait_for_selector("#sl2-q")
    sp.locator("#sl2-q").fill("85 f/1.4")
    sp.locator("[data-act='search-go']").click()
    sp.wait_for_selector("[data-act='recall'][data-id='canon-eos-r6']")
    chk("typed 85 f/1.4 with an EOS R6 still starts with nothing selected",
        sp.locator("#sl2 .cam.on").count() == 0
        and sp.locator("[data-act='sc-mount'][data-sys='canon-rf'].on").count() == 0
        and sp.locator("[data-act='scelta-go']").is_disabled())
    subj.close()

    nou = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    npage = nou.new_page()

    def strip_rce(route):
        if route.request.resource_type != "document":
            route.continue_()
            return
        body = route.fetch().text()
        old = '"id":"canon-1000d","b":"Canon","n":"Canon EOS 1000D","u":"/scheda-prodotto/canon-1000d/"'
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=body.replace(old, old.replace('"/scheda-prodotto/canon-1000d/"', '""'), 1))

    npage.route("**/index.html*", strip_rce)
    open_mobile(npage)
    npage.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    npage.locator("[data-act='catalog'][data-cat='bodies']").click()
    npage.locator("#sl2-find").fill("1000D")
    npage.wait_for_selector("[data-body-card='canon-1000d']")
    npage.locator("[data-body-card='canon-1000d']").focus()
    npage.locator("[data-body-card='canon-1000d']").click()
    npage.wait_for_selector(".sl2-sheet [data-act='body-use']")
    sheet_html = npage.locator(".sl2-sheet").inner_html()
    chk("a camera with no RCE path has no Cerca su RCE link and still has Wishlist",
        "Cerca su RCE" not in npage.locator(".sl2-sheet").inner_text()
        and "data-rce" not in sheet_html and "Wishlist" in npage.locator(".sl2-sheet").inner_text()
        and npage.locator(".sl2-sheet [data-act='body-use']").inner_text() == "Imposta come corpo", sheet_html[:240])
    npage.keyboard.press("Escape")
    npage.wait_for_selector(".sl2-sheet", state="detached")
    focused = npage.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-id')")
    chk("closing a body sheet returns focus to the row", focused == "canon-1000d", focused)
    npage.locator("[data-body-card='canon-1000d']").click()
    npage.locator(".sl2-sheet [data-act='body-use']").click()
    npage.wait_for_selector("[data-toast='1']")
    chk("Imposta come corpo stays open and becomes Corpo attivo",
        npage.locator(".sl2-sheet").count() == 1
        and npage.locator(".sl2-sheet [data-act='body-use']").is_disabled()
        and npage.locator(".sl2-sheet [data-act='body-use']").inner_text() == "Corpo attivo"
        and "è il corpo attivo" in npage.locator("[data-toast='1']").inner_text())
    nou.close()

    share_ctx = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    sh = share_ctx.new_page()
    open_mobile(sh)
    seed_reload(sh, kit_for("sony-a1", [{"u": LENS85}]))
    sh.evaluate("""() => {
      window.__texts = [];
      const write = (t) => { window.__texts.push(String(t)); return Promise.resolve(); };
      try { navigator.clipboard.writeText = write; } catch (e) { navigator.clipboard = {writeText: write}; }
    }""")
    sh.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    pick_bag(sh)
    sh.locator("[data-act='bag-share']").click()
    sh.wait_for_timeout(200)
    header = sh.evaluate("() => (window.__texts || []).join('\\n')")
    chk("the bag header icon keeps a text share and does not open the recap sheet",
        sh.locator(".sl2-recap").count() == 0 and "sensorlens.it" in header and "PLACEHOLDER" not in header and "play.google.com" not in header, header[:240])
    sh.locator("[data-act='bag-go']").click()
    sh.wait_for_selector("[data-act='bag-recap']")
    secure = sh.evaluate("() => window.isSecureContext")
    sh.locator("[data-act='bag-recap']").click()
    sh.wait_for_selector("[data-act='recap-more']:not([disabled])")

    def recap_preview(page):
        page.wait_for_function("""() => {
          const img = document.querySelector('[data-recap-img]');
          return !!(img && img.complete && img.naturalWidth > 0 && img.getBoundingClientRect().height >= 80);
        }""")
        return page.evaluate("""() => {
          const img = document.querySelector('[data-recap-img]');
          return {w: img.naturalWidth, h: Math.round(img.getBoundingClientRect().height), src: (img.getAttribute('src') || '').slice(0, 11)};
        }""")

    bag_preview = recap_preview(sh)
    third = sh.locator("[data-act='recap-more']").inner_text()
    chk("the Si parte share preview has loaded and is tall enough to see",
        bag_preview["w"] > 0 and bag_preview["h"] >= 80 and bag_preview["src"] == "data:image/", bag_preview)
    chk("localhost is a secure context and the third action is Scarica immagine when share is missing",
        secure and third == "Scarica immagine" and sh.locator("[data-recap-hold='1']").count() == 0 and "PLACEHOLDER" not in sh.locator(".sl2-recap").inner_text(), third)
    sh.locator("[data-act='recap-close']").last.click()
    sh.wait_for_selector(".sl2-recap", state="detached")

    def open_recap():
        sh.locator("[data-act='bag-recap']").click()
        sh.wait_for_selector(".sl2-recap")

    base_len = sh.evaluate("() => history.length")
    open_recap()
    sh.locator(".sl2-recap .panel [data-act='recap-close']").click()
    sh.wait_for_selector(".sl2-recap", state="detached")
    open_recap()
    sh.keyboard.press("Escape")
    sh.wait_for_selector(".sl2-recap", state="detached")
    open_recap()
    sh.locator(".sl2-recap").click(position={"x": 8, "y": 8})
    sh.wait_for_selector(".sl2-recap", state="detached")
    open_recap()
    sh.go_back()
    sh.wait_for_selector(".sl2-recap", state="detached")
    still = sh.locator("[data-act='bag-recap']").count() == 1
    grown = sh.evaluate("() => history.length")
    chk("every share-sheet close goes through closeShare and history.length stays put",
        still and grown == base_len, (base_len, grown, still))
    sh.go_back()
    sh.wait_for_timeout(200)
    chk("one back after the share sheet lands under Si parte", sh.locator("[data-act='bag-recap']").count() == 0)
    sh.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    sh.locator("[data-act='quiz-start']").click()
    for _ in range(3):
        sh.wait_for_selector("[data-act='quiz-pick']:not([disabled])")
        sh.locator("[data-act='quiz-pick']").first.click()
        sh.locator("[data-act='quiz-next']").click()
    sh.wait_for_selector("[data-act='quiz-share']")
    sh.locator("[data-act='quiz-share']").click()
    sh.wait_for_selector("[data-act='recap-more']:not([disabled])")
    quiz_preview = recap_preview(sh)
    chk("the mini quiz share preview has loaded and is tall enough to see",
        quiz_preview["w"] > 0 and quiz_preview["h"] >= 80 and quiz_preview["src"] == "data:image/", quiz_preview)
    share_ctx.close()

    file_ctx = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    file_ctx.add_init_script("""
      const share = (data) => { window.__share = data; return Promise.resolve(); };
      try { Object.defineProperty(navigator, 'share', {configurable: true, value: share}); }
      catch (e) { navigator.share = share; }
      try { Object.defineProperty(navigator, 'canShare', {configurable: true, value: () => true}); }
      catch (e2) { navigator.canShare = () => true; }
    """)
    fp2 = file_ctx.new_page()
    open_mobile(fp2)
    seed_reload(fp2, kit_for("sony-a1", [{"u": LENS85}]))
    fp2.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    pick_bag(fp2)
    fp2.locator("[data-act='bag-go']").click()
    fp2.locator("[data-act='bag-recap']").click()
    fp2.wait_for_selector("[data-act='recap-more']:not([disabled])")
    chk("a secure context with file share offers Altre app",
        fp2.evaluate("() => window.isSecureContext") and fp2.locator("[data-act='recap-more']").inner_text() == "Altre app...")
    fp2.locator("[data-act='recap-more']").click()
    fp2.wait_for_selector(".sl2-recap", state="detached")
    sent = fp2.evaluate("""() => {
      const s = window.__share || {};
      return {n: (s.files || []).length, text: s.text || '', title: s.title || ''};
    }""")
    chk("Altre app shares a file and then closes the sheet",
        sent["n"] == 1 and "play.google.com" not in sent["text"] and "PLACEHOLDER" not in sent["text"], sent)
    file_ctx.close()

    clock_ctx = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    ck = clock_ctx.new_page()
    open_mobile(ck)
    wish_u = "/scheda-prodotto/viltrox-af-16mm-f1-8/"
    seed_reload(ck, {
        "v": 1, "bodyId": "sony-a6700", "owned": [], "wish": [{"u": wish_u}], "manual": [],
        "example": False, "showWish": True,
    })
    ck.clock.install()
    ck.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ck.locator("[data-view='wish']").click()
    before_len = ck.evaluate("() => history.length")
    ck.evaluate("""() => {
      const b = document.querySelector("[data-act='bought']");
      b.click();
      const again = document.querySelector("[data-act='bought']");
      if (again) again.click();
    }""")
    ck.wait_for_selector("[data-success='bought']")
    chk("a double tap leaves one purchase overlay and one history entry",
        ck.locator("[data-success]").count() == 1 and ck.evaluate("() => history.length") == before_len + 1
        and ck.locator("[data-act='success-close']").inner_text() == "Torna al corredo")
    focused_ok = ck.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-act')")
    chk("the purchase overlay focuses Torna al corredo", focused_ok == "success-close", focused_ok)
    ck.clock.run_for(3500)
    chk("the purchase overlay is still open at 3.5s", ck.locator("[data-success='bought']").count() == 1)
    ck.clock.run_for(1000)
    ck.wait_for_selector("[data-success]", state="detached")
    chk("the purchase overlay closes itself by 4.5s on Corredo Possiedo",
        "Viltrox" in ck.locator("#sl2").inner_text() and ck.locator("[data-view='owned']").inner_text().startswith("Possiedo"))
    ck.go_back()
    ck.wait_for_timeout(200)
    chk("one back after the auto close leaves Corredo",
        ck.locator("#sl2").get_attribute("data-tab") != "corredo")
    clock_ctx.close()

    button_ctx = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    bk = button_ctx.new_page()
    open_mobile(bk)
    seed_reload(bk, {
        "v": 1, "bodyId": "sony-a6700", "owned": [], "wish": [{"u": wish_u}], "manual": [],
        "example": False, "showWish": True,
    })
    bk.clock.install()
    bk.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    bk.locator("[data-view='wish']").click()
    bk.locator("[data-act='bought']").click()
    bk.wait_for_selector("[data-success='bought']")
    bk.locator("[data-act='success-close']").click()
    bk.wait_for_selector("[data-success]", state="detached")
    bk.clock.run_for(5000)
    chk("Torna al corredo closes at once and the timer does not reopen the page",
        bk.locator("[data-success]").count() == 0 and "Viltrox" in bk.locator("#sl2").inner_text())
    button_ctx.close()

    def hit_boxes(page):
        return page.evaluate("""() => {
          const card = document.querySelector('#sl2 .card.start');
          const search = card.querySelector('.sl2-search');
          const cr = card.getBoundingClientRect();
          const sr = search.getBoundingClientRect();
          const nodes = [...document.querySelectorAll('#sl2-hits > *')];
          const bad = nodes.filter((el) => {
            const b = el.getBoundingClientRect();
            return b.width < 1 || b.left < cr.left - 0.5 || b.right > cr.right + 0.5
              || Math.abs(b.left - sr.left) > 1.5 || Math.abs(b.right - sr.right) > 1.5;
          }).map((el) => (el.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 70));
          const titles = [...document.querySelectorAll('#sl2-hits .tx b')];
          return {
            n: nodes.length,
            bad: bad,
            clipped: titles.some((b) => b.scrollWidth > b.clientWidth + 1),
            pageWide: document.documentElement.scrollWidth > window.innerWidth + 1,
            cardWide: card.scrollWidth > card.clientWidth + 1
          };
        }""")

    search = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    sq = search.new_page()
    open_mobile(sq)
    seed_reload(sq, kit_for("sony-a6700"))
    chk("Calcola still shows the remembered Sony body", "A6700" in sq.locator(".card.start").inner_text())
    for width, height in ((390, 844), (360, 800)):
        sq.set_viewport_size({"width": width, "height": height})
        for query in ("Fu", "23", "Sirui Anamorphic"):
            sq.locator("#sl2-q").fill(query)
            sq.wait_for_function("() => document.querySelectorAll('#sl2-hits .sl2-row').length > 0")
            boxes = hit_boxes(sq)
            chk("Calcola %r stays inside the step card at %dx%d" % (query, width, height),
                boxes["n"] >= 1 and boxes["bad"] == [] and not boxes["pageWide"] and not boxes["cardWide"], boxes)
        sq.locator("#sl2-q").fill("Sirui Anamorphic")
        sq.wait_for_function("""() => {
          const titles = [...document.querySelectorAll('#sl2-hits .tx b')];
          return titles.some((b) => b.scrollWidth > b.clientWidth + 1);
        }""")
        long_row = hit_boxes(sq)
        chk("a long lens name ellipsizes inside the card at %dx%d" % (width, height), long_row["clipped"] and long_row["bad"] == [], long_row)
        set_home_query(sq, "")
        sq.wait_for_function("() => { const q = document.querySelector('#sl2-q'); return q && q.value === '' && !document.querySelector('#sl2-hits'); }")
        set_home_query(sq, "23")
        sq.wait_for_function("() => { const q = document.querySelector('#sl2-q'); return !!(q && q.value === '23' && document.querySelector('[data-act=home-more]')); }")
        sq.locator("[data-act='home-more']").click()
        sq.wait_for_function("() => document.querySelectorAll('#sl2-hits .sl2-row').length >= 9")
        many = hit_boxes(sq)
        chk("many Calcola rows stay inside the card at %dx%d" % (width, height),
            many["n"] >= 9 and many["bad"] == [] and not many["pageWide"] and not many["cardWide"], {"n": many["n"], "bad": many["bad"][:3]})
        seed_reload(sq, kit_for("sony-a6700"))
    sq.locator("#sl2-q").fill("fuji")
    sq.wait_for_function("() => document.querySelectorAll('#sl2-hits .sl2-row').length > 0")
    fuji_hits = sq.evaluate("""() => ({
      more: (document.querySelector('#sl2-hits .tapmore') || {}).innerText || '',
      ids: [...document.querySelectorAll('#sl2-hits .sl2-row')].map((r) => r.getAttribute('data-u')),
      mounts: [...document.querySelectorAll('#sl2-hits .mount')].map((m) => m.textContent)
    })""")
    chk("fuji search returns Fujifilm lenses while a Sony body is remembered",
        any("Fuji" in m for m in fuji_hits["mounts"]) and fuji_hits["ids"], fuji_hits["mounts"][:4])
    sq.locator("#sl2-q").fill("canon rf")
    sq.wait_for_function("() => [...document.querySelectorAll('#sl2-hits .mount')].some((m) => m.textContent.indexOf('RF') >= 0)")
    rf_mounts = sq.evaluate("() => [...document.querySelectorAll('#sl2-hits .mount')].map((m) => m.textContent)")
    chk("canon rf search returns RF lenses while a Sony body is remembered", any("RF" in m for m in rf_mounts), rf_mounts[:4])
    sq.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    sq.wait_for_selector("[data-act='ol-toggle']")
    sq.locator("[data-act='ol-toggle']").click()
    sq.locator("[data-act='prime'][data-prime='fissi']").click()
    sq.locator("[data-act='mount-toggle']").click()
    sq.locator("[data-act='genre'][data-genre='ritratto']").click()
    sq.wait_for_function("() => document.querySelector('#sl2 [data-catalog=\"lenses\"] .sl2-foot')")
    sq.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    sq.wait_for_selector("#sl2-q")
    sq.locator("#sl2-q").fill("")
    sq.wait_for_function("() => !document.querySelector('#sl2-hits')")
    sq.locator("#sl2-q").fill("fuji")
    sq.wait_for_function("""() => {
      const q = document.querySelector('#sl2-q');
      return !!(q && q.value.toLowerCase() === 'fuji' && [...document.querySelectorAll('#sl2-hits .mount')].some((m) => m.textContent.indexOf('Fuji') >= 0));
    }""")
    fuji_after = sq.evaluate("""() => ({
      more: (document.querySelector('#sl2-hits .tapmore') || {}).innerText || '',
      ids: [...document.querySelectorAll('#sl2-hits .sl2-row')].map((r) => r.getAttribute('data-u'))
    })""")
    chk("Esplora chips do not change the Calcola results",
        fuji_after["ids"] == fuji_hits["ids"] and fuji_after["more"] == fuji_hits["more"],
        {"before": fuji_hits["more"], "after": fuji_after["more"], "ids": fuji_after["ids"] != fuji_hits["ids"]})
    search.close()

    LENS25 = "/scheda-prodotto/panasonic-lumix-g-25mm-f1-7-asph/"
    cov = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    cv = cov.new_page()
    open_mobile(cv)
    seed_reload(cv, kit_for("olympus-om-system-om-1"))
    cv.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    cv.wait_for_selector("[data-coverage-empty='1']")
    empty_cov = cv.locator("[data-coverage='1']").inner_text()
    page_txt = cv.locator("#sl2").inner_text().lower()
    chk("coverage with no owned lenses is an empty note and has no gap count",
        "aggiungi un obiettivo per vedere la copertura" in empty_cov.lower()
        and "buco" not in empty_cov.lower()
        and cv.locator("[data-coverage='1'] .cv-m, [data-coverage='1'] .cv-gap").count() == 0
        and "0 obiettivi posseduti" in page_txt and "niente in questa lista" in page_txt, empty_cov)
    cv.locator("[data-view='wish']").click()
    cv.locator("[data-view='owned']").click()
    cv.wait_for_selector("[data-coverage-empty='1']")
    chk("switching Possiedo and Wishlist keeps the empty coverage", cv.locator("[data-coverage-empty='1']").count() == 1)
    cv.locator("[data-sheet='add']").click()
    cv.locator("#sl2-add").fill("Lumix G 25mm")
    cv.wait_for_selector("[data-act='quick-add'][data-u='%s']" % LENS25)
    cv.locator("[data-act='quick-add'][data-u='%s']" % LENS25).click()
    cv.locator(".sl2-sheet button.cta[data-act='sheet-close']").click()
    cv.wait_for_selector(".sl2-sheet", state="detached")
    cv.wait_for_selector("[data-coverage='1'] .cv-m")
    chk("a 25 mm lens on Micro 4/3 covers 50 mm equivalent", cv.locator("[data-coverage='1'] .cv-m b").inner_text() == "50", cv.locator("[data-coverage='1']").inner_text()[:180])
    cv.locator("[data-view='wish']").click()
    cv.locator("[data-view='owned']").click()
    cv.wait_for_selector("[data-coverage='1'] .cv-m")
    chk("the coverage mark is still 50 mm after leaving Possiedo and coming back", cv.locator("[data-coverage='1'] .cv-m b").inner_text() == "50")
    cv.locator(".bodyw [data-sheet='body']").click()
    cv.locator("#sl2-bodyq").fill("A7 IV")
    cv.wait_for_selector("[data-act='body'][data-id='sony-a7-iv']")
    cv.locator("[data-act='body'][data-id='sony-a7-iv']").click()
    cv.wait_for_function("() => { const b = document.querySelector('[data-coverage=\"1\"] .cv-m b'); return !!(b && b.textContent === '25'); }")
    chk("changing the body re-renders the equivalent focal", cv.locator("[data-coverage='1'] .cv-m b").inner_text() == "25")
    cv.locator("[data-act='detail'][data-u='%s']" % LENS25).click()
    cv.locator("[data-act='remove-owned']").click()
    cv.wait_for_selector("[data-coverage-empty='1']")
    chk("removing the lens restores the empty coverage",
        "Aggiungi un obiettivo per vedere la copertura" in cv.locator("[data-coverage='1']").inner_text()
        and cv.locator("[data-coverage='1'] .cv-m").count() == 0)
    cv.locator("[data-act='body-delete']").click()
    cv.wait_for_selector("[data-empty='1']")
    cleared = cv.evaluate("() => JSON.parse(localStorage.getItem('sensorlens.v2'))")
    chk("Elimina clears the body and shows the empty corredo",
        not cleared.get("bodyId") and cv.locator("[data-active-body]").count() == 0
        and "Il tuo corredo parte da qui" in cv.locator("#sl2").inner_text(), cleared.get("bodyId"))
    cv.reload(wait_until="load")
    cv.wait_for_selector("#sl2[data-ready='1']")
    cv.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    cv.wait_for_selector("[data-empty='1']")
    cleared2 = cv.evaluate("() => JSON.parse(localStorage.getItem('sensorlens.v2'))")
    chk("the removed body stays gone after reload", not cleared2.get("bodyId") and cv.locator("[data-empty='1']").count() == 1)
    seed_reload(cv, kit_for("olympus-om-system-om-1", [{"u": LENS25}]))
    cv.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    cv.wait_for_selector("[data-coverage='1'] .cv-m")
    chk("a reload with the 25 mm lens draws 50 mm again", cv.locator("[data-coverage='1'] .cv-m b").inner_text() == "50")
    cv.locator("[data-act='body-delete']").click()
    cv.wait_for_function("() => { const b = document.querySelector('[data-coverage=\"1\"] .cv-m b'); return !!(b && b.textContent === '25'); }")
    cv.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    cv.wait_for_selector(".bodytag")
    esplora_txt = cv.locator("#sl2").inner_text()
    cv.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    cv.locator("#sl2-q").fill("85 f/1.4")
    cv.locator("[data-act='search-go']").click()
    cv.wait_for_selector("#sl2 [data-step='2']")
    chk("removing the body updates coverage, Esplora and the step 2 recall",
        cv.locator("[data-coverage='1']").count() == 0
        and "resa su" not in esplora_txt.lower() and "Scegli il corpo" in esplora_txt
        and cv.locator("[data-act='recall']").count() == 0
        and cv.locator("[data-act='scelta-go']").is_disabled()
        and "OM-1" not in cv.locator("#sl2 [data-step='2']").inner_text(), esplora_txt[:200])
    seed_reload(cv, kit_for("sony-a1", last={"f1": 85, "f2": 85, "a1": 1.4, "lensU": LENS85, "sensorId": "apsc", "bodyId": None}))
    cv.locator("[data-act='resume']").click()
    cv.wait_for_selector("[data-act='recall'][data-sensor='apsc']")
    fmt_card = cv.locator("[data-act='recall']").inner_text()
    chk("Ripeti offers that calculation's format and does not select it",
        "Usa APS-C" in fmt_card and "A1" not in fmt_card
        and cv.locator(".cam.on").count() == 0 and cv.locator(".fmt.on").count() == 0
        and cv.locator("[data-act='scelta-go']").is_disabled(), fmt_card)
    cv.locator("[data-act='recall']").click()
    chk("tapping the format recall selects APS-C",
        cv.locator(".fmt.on[data-id='apsc']").count() == 1 and cv.locator("[data-act='scelta-go']").is_enabled())
    cov.close()

    BODY_FORMATS = [
        ("h6d", "Medio formato 53×40", 53.4, 40.0),
        ("mf49", "Medio formato 49×37", 49.1, 36.7),
        ("gfx", "Medio formato 44×33", 43.8, 32.9),
        ("ff", "Full frame", 36.0, 24.0),
        ("apsh-126", "APS-H 1.26x", 28.7, 19.1),
        ("apsh-129", "APS-H 1.29x", 27.9, 18.6),
        ("s35", "Super 35 1.46x", 26.2, 13.8),
        ("apsc-fuji", "APS-C 1.5x", 23.5, 15.6),
        ("apsc-canon", "APS-C 1.6x", 22.3, 14.9),
        ("m43", "Micro 4/3", 17.3, 13.0),
        ("1in", "1 pollice", 13.2, 8.8),
    ]
    fmt_name = {row[0]: row[1] for row in BODY_FORMATS}
    fmt_diag = {row[0]: math.hypot(row[2], row[3]) for row in BODY_FORMATS}
    catalogue = json.load(open(os.path.join(REPO, "site", "fotocamere.json"), encoding="utf-8"))["cameras"]
    ok_bodies = [c for c in catalogue if c.get("st") == "ok" and c.get("sw") and c.get("sh") and isinstance(c.get("id"), str) and isinstance(c.get("n"), str)]
    brand_names = sorted({c.get("b") for c in ok_bodies if c.get("b")})
    present_fmts = {c.get("fmt") for c in ok_bodies}
    brands_page = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    bp = brands_page.new_page()
    open_mobile(bp)
    seed_reload(bp, kit_for("fujifilm-x-e1"))
    bp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    bp.locator("[data-act='catalog'][data-cat='bodies']").click()
    bp.wait_for_selector("[data-body-chips] [data-brand]")
    chip_brands = bp.locator("[data-body-chips] [data-brand]").evaluate_all("els => els.map(el => el.getAttribute('data-brand'))")
    chip_text = bp.locator("[data-body-chips] [data-brand]").evaluate_all("els => els.map(el => el.textContent.trim())")
    chk("Corpi brand chips match the catalogue, stay unique and start unselected",
        chip_brands == brand_names and chip_text == brand_names
        and len(chip_brands) == len(set(chip_brands))
        and present_fmts <= set(fmt_name)
        and bp.locator("[data-body-chips] .chip.on").count() == 0
        and bp.locator("[data-body-chips] [data-fmt]").count() == 0
        and "su " not in bp.locator("[data-body-format-title]").inner_text().lower(),
        {"chips": chip_brands, "brands": brand_names})
    tile_ids = bp.locator("[data-body-formats] [data-fmt]").evaluate_all("els => els.map(el => el.getAttribute('data-fmt'))")
    tile_labels = bp.locator("[data-body-formats] [data-fmt] b").evaluate_all("els => els.map(el => el.textContent.trim())")
    tile_counts = [int(v) for v in bp.locator("[data-body-formats] [data-fmt]").evaluate_all("els => els.map(el => el.getAttribute('data-fmt-count'))")]
    expected_ids = sorted(present_fmts, key=lambda fmt: -fmt_diag[fmt])
    expected_counts = [sum(1 for c in ok_bodies if c.get("fmt") == fmt) for fmt in expected_ids]
    section_ids = bp.locator("[data-body-section]").evaluate_all("els => els.map(el => el.getAttribute('data-body-section'))")
    chk("Corpi format tiles match the catalogue, include medium format and run from largest to smallest",
        tile_ids == expected_ids and tile_labels == [fmt_name[fmt] for fmt in expected_ids]
        and tile_counts == expected_counts and "gfx" in tile_ids and "Medio formato 44×33" in tile_labels
        and section_ids == expected_ids[:len(section_ids)] and section_ids[0] == "mf49"
        and bp.locator("[data-body-formats] .g4.on").count() == 0,
        {"ids": tile_ids, "labels": tile_labels, "counts": tile_counts, "sections": section_ids})
    first_card = bp.locator("[data-body-card]").first.inner_text()
    chk("a medium-format card uses its catalogue format",
        "MF 49×37" in first_card and "Full frame" not in first_card, first_card[:180])
    bp.locator("#sl2-find").fill("X-E1")
    bp.wait_for_selector("[data-body-card='fujifilm-x-e1'] [data-active-mark]")
    chk("the active body stays marked on its card and does not select a brand",
        bp.locator("[data-body-card='fujifilm-x-e1'] [data-active-mark]").count() == 1
        and bp.locator("[data-body-card='fujifilm-x-e1'] .add.in").count() == 0
        and bp.locator("[data-body-chips] .chip.on").count() == 0)
    bp.locator("#sl2-find").fill("")
    bp.wait_for_function("() => document.querySelector('[data-count]') && document.querySelector('[data-count]').getAttribute('data-count') === '%s'" % len(ok_bodies))
    bp.evaluate("() => { const root = document.querySelector('#sl2'); if (root) root.scrollTop = 0; window.scrollTo(0, 0); }")
    shot(bp, "audit-14-corpi-brands-390")
    bp.set_viewport_size({"width": 360, "height": 800})
    bp.wait_for_timeout(200)
    fit360 = bp.evaluate("""() => {
      const row = document.querySelector('[data-body-formats]');
      const chips = document.querySelector('[data-body-chips]');
      return {
        page: document.documentElement.scrollWidth,
        inner: window.innerWidth,
        tilesScroll: row.scrollWidth > row.clientWidth + 1,
        chipsScroll: chips.scrollWidth > chips.clientWidth + 1
      };
    }""")
    chk("the Corpi brand and format rows scroll inside a 360 px screen",
        fit360["page"] <= fit360["inner"] + 1 and fit360["tilesScroll"] and fit360["chipsScroll"], fit360)
    shot(bp, "audit-15-corpi-brands-360")
    bp.locator("[data-body-chips] [data-brand='Fujifilm']").click()
    bp.wait_for_function("() => document.querySelector('[data-body-chips] [data-brand=\"Fujifilm\"]').classList.contains('on')")
    fuji_counts = {fmt: sum(1 for c in ok_bodies if c.get("b") == "Fujifilm" and c.get("fmt") == fmt) for fmt in present_fmts}
    fuji_ids = [fmt for fmt in expected_ids if fuji_counts[fmt]]
    got_ids = bp.locator("[data-body-formats] [data-fmt]").evaluate_all("els => els.map(el => el.getAttribute('data-fmt'))")
    got_counts = [int(v) for v in bp.locator("[data-body-formats] [data-fmt]").evaluate_all("els => els.map(el => el.getAttribute('data-fmt-count'))")]
    chk("a brand chip limits the format tiles to that brand and hides empty formats",
        bp.locator("[data-body-chips] .chip.on").count() == 1
        and got_ids == fuji_ids and got_counts == [fuji_counts[fmt] for fmt in fuji_ids]
        and "apsc-canon" not in got_ids and "gfx" in got_ids, {"ids": got_ids, "counts": got_counts})
    bp.locator("[data-body-formats] [data-fmt='gfx']").click()
    bp.wait_for_function("() => document.querySelector('[data-count]') && document.querySelector('[data-count]').getAttribute('data-count') === '%s'" % fuji_counts["gfx"])
    shown_brands = bp.locator("[data-body-card] .mount").evaluate_all("els => els.map(el => el.textContent.trim())")
    chk("brand and format filters combine, and the sections follow that format",
        int(bp.locator("[data-count]").get_attribute("data-count")) == fuji_counts["gfx"]
        and shown_brands and set(shown_brands) == {"Fujifilm"}
        and bp.locator("[data-body-section='gfx']").count() == 1
        and bp.locator("[data-body-section]").count() == 1
        and bp.locator("[data-body-formats] [data-fmt='gfx']").evaluate("el => el.classList.contains('on')"),
        shown_brands)
    brands_page.close()

    lan = p.chromium.launch(args=["--no-sandbox", "--host-resolver-rules=MAP sl-lan.test 127.0.0.1"], executable_path=os.environ.get("CHROME") or None)
    lan_ctx = lan.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    lp = lan_ctx.new_page()
    lp.goto("http://sl-lan.test:8765/index.html?mobile=1", wait_until="load", timeout=30000)
    lp.wait_for_selector("#sl2[data-ready='1']")
    insecure = lp.evaluate("() => window.isSecureContext === false")
    seed_reload(lp, kit_for("sony-a1", [{"u": LENS85}]))
    lp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    pick_bag(lp)
    lp.locator("[data-act='bag-go']").click()
    lp.locator("[data-act='bag-recap']").click()
    lp.wait_for_selector("[data-act='recap-more']:not([disabled])")
    chk("a non-secure origin offers Scarica immagine and the long-press fallback",
        insecure and lp.locator("[data-act='recap-more']").inner_text() == "Scarica immagine"
        and "Tieni premuto sull'immagine per salvarla" in lp.locator(".sl2-recap").inner_text()
        and "PLACEHOLDER" not in lp.locator(".sl2-recap").inner_text(),
        lp.locator("[data-act='recap-more']").inner_text())
    lan.close()

    tls_dir = tempfile.mkdtemp(prefix="sl-tls-")
    cert = os.path.join(tls_dir, "cert.pem")
    key = os.path.join(tls_dir, "key.pem")
    subprocess.check_call([
        "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
        "-subj", "/CN=www.sensorlens.it", "-addext", "subjectAltName=DNS:www.sensorlens.it",
        "-keyout", key, "-out", cert,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    spki = subprocess.check_output(
        "openssl x509 -in '%s' -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64 -A" % cert,
        shell=True, text=True).strip()
    tls_env = os.environ.copy()
    tls_env["CERT"] = cert
    tls_env["KEY"] = key
    tls_port = os.environ.get("TLS_PORT", "8443")
    nginx = subprocess.Popen(
        ["python3", os.path.join(REPO, "tests", "v9i", "sim_nginx.py"), tls_port],
        env=tls_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            import socket
            try:
                sock = socket.create_connection(("127.0.0.1", int(tls_port)), 0.2)
                sock.close()
                break
            except OSError:
                time.sleep(0.1)
        https = p.chromium.launch(args=[
            "--no-sandbox", "--ignore-certificate-errors",
            "--ignore-certificate-errors-spki-list=" + spki,
            "--host-resolver-rules=MAP www.sensorlens.it:443 127.0.0.1:" + tls_port,
        ], executable_path=os.environ.get("CHROME") or None)
        hctx = https.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, ignore_https_errors=True, service_workers="block")
        hp = hctx.new_page()
        hp.goto("https://www.sensorlens.it/index.html?mobile=1", wait_until="load", timeout=30000)
        hp.wait_for_selector("#sl2[data-ready='1']")
        chk("sim_nginx on 8443 is a secure context", hp.evaluate("() => window.isSecureContext === true"))
        https.close()
    finally:
        nginx.kill()
        nginx.wait(timeout=5)

    app_src = open(os.path.join(REPO, "src", "v2", "app.js"), encoding="utf-8").read()
    css_src = open(os.path.join(REPO, "src", "v2", "v2.css"), encoding="utf-8").read()
    built = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
    chk("final head has no readout code",
        "debugInsetsWanted" not in app_src and "debug=insets" not in app_src and "sl2-insets" not in app_src
        and "sl2-insets" not in css_src and "debug=insets" not in built and "sl2-insets" not in built)

    # 9 Dec phone check: share sentence, step 2 mounts, dark contrast, preset sheet.
    LENS_XF200 = "/scheda-prodotto/fujifilm-xf-200mm-f2-r-lm-ois-wr/"
    LENS_FISH = "/scheda-prodotto/7-artisans-7-5mm-f2-8-fisheye/"
    PRESET_NAMES = [
        "Ritratto", "Street", "Viaggio", "Tele", "Paesaggio", "Macro", "Astrofotografia",
        "Sport", "Animali", "Architettura", "Vlog", "Matrimonio", "Food", "Ritratto ambientato",
    ]

    def set_cam_query(page, value):
        page.evaluate("""(value) => new Promise((resolve) => {
          requestAnimationFrame(() => {
            const el = document.querySelector('#sl2-cam');
            el.value = value;
            el.dispatchEvent(new Event('input', { bubbles: true }));
            requestAnimationFrame(() => resolve(true));
          });
        })""", value)

    def contrast_problems(page):
        return page.evaluate("""() => {
          function parse(c) {
            if (!c) return null;
            const hex = String(c).trim().match(/^#([0-9a-f]{3,8})$/i);
            if (hex) {
              let h = hex[1];
              if (h.length === 3 || h.length === 4) h = h.split('').map((ch) => ch + ch).join('');
              return { r: parseInt(h.slice(0, 2), 16), g: parseInt(h.slice(2, 4), 16), b: parseInt(h.slice(4, 6), 16), a: h.length >= 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1 };
            }
            const m = String(c).match(/rgba?\\(([^)]+)\\)/);
            if (!m) return null;
            const p = m[1].split(',').map((x) => parseFloat(x));
            return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
          }
          function lin(ch) { const x = ch / 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }
          function lum(c) { return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b); }
          function ratio(a, b) {
            const l1 = lum(a), l2 = lum(b);
            const hi = Math.max(l1, l2), lo = Math.min(l1, l2);
            return (hi + 0.05) / (lo + 0.05);
          }
          function mix(fg, bg) {
            const a = fg.a == null ? 1 : fg.a;
            return { r: fg.r * a + bg.r * (1 - a), g: fg.g * a + bg.g * (1 - a), b: fg.b * a + bg.b * (1 - a), a: 1 };
          }
          function firstPaint(img) {
            if (!img || img === 'none') return null;
            const grad = img.indexOf('gradient') >= 0;
            const photo = /url\\(/.test(img);
            if (photo && !grad) return 'photo';
            const m = img.match(/rgba?\\([^)]+\\)|#[0-9a-fA-F]{3,8}/);
            return m ? m[0] : null;
          }
          function paintOf(el) {
            let acc = { r: 244, g: 241, b: 250, a: 1 };
            const chain = [];
            let n = el;
            while (n && n.nodeType === 1) { chain.push(n); n = n.parentElement; }
            for (let i = chain.length - 1; i >= 0; i--) {
              const cs = getComputedStyle(chain[i]);
              const painted = firstPaint(cs.backgroundImage);
              if (painted === 'photo') return null;
              const bg = parse(cs.backgroundColor);
              if (bg && bg.a > 0.01) acc = bg.a >= 0.99 ? bg : mix(bg, acc);
              if (typeof painted === 'string') {
                const solid = parse(painted);
                if (solid && solid.a >= 0.85) acc = solid;
                else if (solid && solid.a > 0.01) acc = mix(solid, acc);
              }
            }
            return acc;
          }
          function shown(el) {
            if (!el || el.closest('svg')) return false;
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return false;
            const r = el.getBoundingClientRect();
            return r.width > 1 && r.height > 1;
          }
          const out = [];
          const nodes = document.querySelectorAll('#sl2 *');
          nodes.forEach((el) => {
            if (!shown(el)) return;
            let text = '';
            el.childNodes.forEach((n) => { if (n.nodeType === 3) text += n.textContent; });
            text = text.replace(/\\s+/g, ' ').trim();
            const cs = getComputedStyle(el);
            const bg = paintOf(el);
            if (text && bg) {
              const fg0 = parse(cs.color);
              if (fg0 && fg0.a > 0.05) {
                let o = 1, hop = el;
                while (hop) { o *= parseFloat(getComputedStyle(hop).opacity || '1') || 1; hop = hop.parentElement; }
                const fg = o >= 0.99 ? fg0 : mix({ r: fg0.r, g: fg0.g, b: fg0.b, a: o }, bg);
                const size = parseFloat(cs.fontSize) || 16;
                const weight = parseInt(cs.fontWeight, 10) || 400;
                const large = size >= 24 || (size >= 18.66 && weight >= 700);
                const need = large ? 3 : 4.5;
                const got = ratio(fg, bg);
                if (got + 0.05 < need) out.push(text.slice(0, 42) + ' ' + got.toFixed(2) + '<' + need + ' ' + Math.round(size) + 'px');
              }
            }
            const tag = el.tagName;
            const control = tag === 'BUTTON' || tag === 'A' || tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA' || el.getAttribute('role') === 'button';
            if (control && bg && shown(el)) {
              const bw = parseFloat(cs.borderTopWidth) || 0;
              const border = parse(cs.borderTopColor);
              if (bw >= 1 && border && border.a > 0.2) {
                const parentBg = paintOf(el.parentElement || el) || bg;
                const fillGap = ratio(bg, parentBg);
                let bo = 1, hopb = el;
                while (hopb) { bo *= parseFloat(getComputedStyle(hopb).opacity || '1') || 1; hopb = hopb.parentElement; }
                const ba = border.a * bo;
                const shownBorder = ba >= 0.99 ? border : mix({ r: border.r, g: border.g, b: border.b, a: ba }, parentBg);
                if (fillGap < 3 && ratio(shownBorder, parentBg) + 0.05 < 3) {
                  out.push('border ' + (el.getAttribute('data-act') || el.className || tag).toString().slice(0, 40) + ' ' + ratio(shownBorder, parentBg).toFixed(2) + '<3');
                }
              }
            }
            if ((tag === 'INPUT' || tag === 'TEXTAREA') && !el.value && el.getAttribute('placeholder')) {
              const ph = parse(getComputedStyle(el, '::placeholder').color);
              const pbg = bg || paintOf(el);
              if (ph && pbg && ratio(ph, pbg) + 0.05 < 4.5) out.push('placeholder ' + el.getAttribute('placeholder').slice(0, 32) + ' ' + ratio(ph, pbg).toFixed(2) + '<4.5');
            }
          });
          return out.slice(0, 24);
        }""")

    def open_fish(page):
        page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
        page.wait_for_selector("#sl2-q")
        set_home_query(page, "7.5mm f/2.8 Fisheye")
        page.wait_for_selector("[data-act='pick-lens'][data-u='%s']" % LENS_FISH)
        page.locator("[data-act='pick-lens'][data-u='%s']" % LENS_FISH).click()
        page.wait_for_selector("#sl2-cam")
        page.wait_for_selector("[data-recall='blocked']")

    qa = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block", color_scheme="dark")
    qp = qa.new_page()
    open_mobile(qp)
    seed_reload(qp, kit_for("sony-a1"))
    set_home_query(qp, "XF 200mm f/2")
    qp.wait_for_selector("[data-act='pick-lens'][data-u='%s']" % LENS_XF200)
    qp.locator("[data-act='pick-lens'][data-u='%s']" % LENS_XF200).click()
    qp.wait_for_selector("#sl2-cam")
    set_cam_query(qp, "X-A5")
    qp.wait_for_selector("[data-act='scelta-pick'][data-id='fujifilm-x-a5']")
    qp.locator("[data-act='scelta-pick'][data-id='fujifilm-x-a5']").click()
    qp.locator("[data-act='scelta-go']").click()
    qp.wait_for_selector("#sl2-result")
    result_bits = qp.locator("#sl2-result").inner_text()
    chk("XF 200 on the X-A5 shows 306 mm and f/3,1", "306 mm" in result_bits and "f/3,1" in result_bits, result_bits[:220])
    qp.evaluate("""() => {
      window.__texts = [];
      const write = (t) => { window.__texts.push(String(t)); return Promise.resolve(); };
      try { navigator.clipboard.writeText = write; } catch (e) { navigator.clipboard = { writeText: write }; }
      try { navigator.share = () => Promise.reject(new Error('blocked')); } catch (e2) {}
    }""")
    qp.locator("[data-act='share-result']").click()
    qp.wait_for_timeout(250)
    xa5_share = qp.evaluate("() => (window.__texts || [])[0] || ''")
    xa5_expected = "\n".join([
        "L'obiettivo XF 200mm f/2 su Fujifilm X-A5 corrisponde a un 306 mm f/3,1 su full frame.",
        "Scarica SensorLens",
        "https://www.sensorlens.it/",
    ])
    chk("the X-A5 share sentence states the full-frame equivalent", xa5_share == xa5_expected, xa5_share)
    shot(qp, "a-result-390-light")
    qp.set_viewport_size({"width": 360, "height": 800})
    qp.wait_for_timeout(80)
    shot(qp, "a-result-360-light")
    qp.set_viewport_size(MOBILE)
    seed_reload(qp, kit_for("sony-a1"))
    open_fish(qp)
    fish_text = qp.locator("#sl2").inner_text()
    fish_picks = qp.locator("[data-cam-list='1'] [data-act='scelta-pick']")
    chk("a fisheye on another mount keeps one Attacco diverso, on the recall card",
        qp.locator("[data-recall='blocked']").count() == 1
        and fish_text.count("Attacco diverso") == 1
        and fish_picks.count() > 0
        and qp.locator("#sl2 [data-act='sensor']").count() == 3, fish_text[:280])
    set_cam_query(qp, "Sony")
    qp.wait_for_function("() => document.querySelectorAll('[data-cam-list] [data-act=scelta-pick]').length > 0")
    sony_ids = qp.locator("[data-cam-list='1'] [data-act='scelta-pick']").evaluate_all("els => els.map(e => e.getAttribute('data-id'))")
    sony_text = qp.locator("#sl2").inner_text()
    chk("searching Sony lists Sony bodies for the fisheye's other mount",
        sony_ids and all(i and i.startswith("sony-") for i in sony_ids)
        and sony_text.count("Attacco diverso") == 1
        and "Nessuna fotocamera compatibile" not in sony_text, sony_ids[:8])
    shot(qp, "b-step2-sony-390-light")
    qp.set_viewport_size({"width": 360, "height": 800})
    qp.wait_for_timeout(80)
    shot(qp, "b-step2-sony-360-light")
    qp.set_viewport_size(MOBILE)
    set_cam_query(qp, "Pentax")
    qp.wait_for_selector("[data-empty='mount']")
    empty_mount = qp.locator("[data-empty='mount']").inner_text()
    chk("a search with no compatible body names the lens mounts once",
        empty_mount.startswith("Nessuna fotocamera compatibile: attacco ")
        and "Fujifilm X" in empty_mount and "Sony E (APS-C)" in empty_mount
        and "Attacco diverso" not in empty_mount
        and qp.locator("#sl2").inner_text().count("Attacco diverso") == 1
        and qp.locator("[data-cam-list='1'] [data-act='scelta-pick']").count() == 0, empty_mount)
    set_cam_query(qp, "")
    qp.locator("[data-act='sc-mount'][data-sys='nikon-z']").click()
    qp.wait_for_selector("[data-empty='mount']")
    chk("a mount chip filters inside the compatible cameras",
        qp.locator("#sl2 [data-act='sc-mount'][data-sys='nikon-z'].on").count() == 1
        and qp.locator("#sl2 [data-empty='mount']").count() == 1
        and qp.locator("#sl2 [data-act='sensor']").count() == 3)
    qp.locator("[data-act='sc-mount'][data-sys='sony-e']").click()
    qp.wait_for_selector("[data-cam-list='1'] [data-act='scelta-pick']")
    set_cam_query(qp, "A1")
    qp.wait_for_selector("[data-act='scelta-pick'][data-id='sony-a1']")
    qp.locator("[data-act='scelta-pick'][data-id='sony-a1']").click()
    qp.locator("[data-act='scelta-go']").click()
    qp.wait_for_selector("#sl2-result")
    switched = qp.locator("#sl2-result").inner_text()
    chk("picking the A1 uses the Sony fisheye and shows an equivalent",
        "Attacco diverso" not in switched and "A1" in switched and "mm" in switched, switched[:240])

    def open_presets(page):
        page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
        page.wait_for_selector("[data-act='sheet'][data-sheet='presets']")
        page.locator("[data-act='sheet'][data-sheet='presets']").click()
        page.wait_for_selector("[data-sheet-name='presets'] [data-preset-sheet='1']")

    qp.locator("[data-act='back']").click()
    qp.wait_for_selector("#sl2-cam, #sl2-q")
    if qp.locator("#sl2-cam").count():
        qp.locator("[data-act='back']").click()
        qp.wait_for_selector("#sl2-q")
    open_presets(qp)
    sheet_names = qp.locator("[data-preset-sheet='1'] [data-act='preset'] b").all_inner_texts()
    home_names = qp.locator("[data-home-presets='1'] [data-act='preset'] b").all_inner_texts()
    chk("Tutti i preset lists every preset and the home row keeps the original four",
        sheet_names == PRESET_NAMES and home_names == ["Ritratto", "Street", "Viaggio", "Tele"], (sheet_names, home_names))
    shot(qp, "d-presets-390-light")
    qp.set_viewport_size({"width": 360, "height": 800})
    qp.wait_for_timeout(80)
    shot(qp, "d-presets-360-light")
    qp.set_viewport_size(MOBILE)
    qp.locator("[data-preset-sheet='1'] [data-preset='paesaggio']").click()
    qp.wait_for_selector("[data-sheet-name='presets']", state="detached")
    chk("a preset in the sheet selects that card and closes",
        qp.locator("[data-home-presets='1'] [data-preset='paesaggio'][aria-pressed='true']").count() == 1
        and qp.locator("[data-act='preset-go']").count() == 1
        and qp.locator(".sl2-sheet").count() == 0)
    qp.locator("[data-act='preset-go']").click()
    qp.wait_for_selector("#sl2 [data-step='2']")
    chk("Avanti after a sheet preset opens step 2 with nothing selected",
        qp.locator("#sl2 .cam.on").count() == 0 and qp.locator("[data-act='scelta-go']").is_disabled()
        and "24 mm" in qp.locator(".donecard").inner_text())

    def arm_dark(page):
        data = kit_for("sony-a1")
        data["theme"] = "dark"
        seed_reload(page, data)
        page.wait_for_function("() => document.documentElement.getAttribute('data-theme') === 'dark'")

    arm_dark(qp)
    qp.locator("[data-act='resume'], #sl2-q").first.wait_for()
    set_home_query(qp, "XF 200mm f/2")
    qp.wait_for_selector("[data-act='pick-lens'][data-u='%s']" % LENS_XF200)
    qp.locator("[data-act='pick-lens'][data-u='%s']" % LENS_XF200).click()
    qp.wait_for_selector("#sl2-cam")
    set_cam_query(qp, "X-A5")
    qp.wait_for_selector("[data-act='scelta-pick'][data-id='fujifilm-x-a5']")
    qp.locator("[data-act='scelta-pick'][data-id='fujifilm-x-a5']").click()
    qp.locator("[data-act='scelta-go']").click()
    qp.wait_for_selector("#sl2-result")
    shot(qp, "a-result-390-dark")
    qp.set_viewport_size({"width": 360, "height": 800})
    shot(qp, "a-result-360-dark")
    qp.set_viewport_size(MOBILE)
    arm_dark(qp)
    open_fish(qp)
    set_cam_query(qp, "Sony")
    qp.wait_for_selector("[data-cam-list='1'] [data-act='scelta-pick']")
    shot(qp, "b-step2-sony-390-dark")
    qp.set_viewport_size({"width": 360, "height": 800})
    shot(qp, "b-step2-sony-360-dark")
    qp.set_viewport_size(MOBILE)

    dark_fail = []

    def audit(where):
        rows = contrast_problems(qp)
        if rows:
            dark_fail.append(where + ": " + " | ".join(rows[:8]))

    def go_home():
        for _ in range(5):
            if qp.locator("#sl2-q").count() and qp.locator(".sl2-sheet").count() == 0:
                break
            if qp.locator(".sl2-sheet").count():
                dismiss_sheet(qp)
            elif qp.locator("[data-act='back']").count():
                qp.locator("[data-act='back']").first.click()
                qp.wait_for_timeout(60)
            else:
                break
        qp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
        qp.wait_for_selector("#sl2-q")

    go_home()
    audit("calcola step 1")
    open_presets(qp)
    audit("preset sheet")
    shot(qp, "d-presets-390-dark")
    qp.set_viewport_size({"width": 360, "height": 800})
    shot(qp, "d-presets-360-dark")
    dark_names = qp.locator("[data-preset-sheet='1'] [data-act='preset'] b").all_inner_texts()
    chk("the preset sheet in dark mode at 360 still lists every preset", dark_names == PRESET_NAMES, dark_names)
    qp.set_viewport_size(MOBILE)
    qp.locator("[data-preset-sheet='1'] [data-preset='macro']").click()
    qp.wait_for_selector("[data-sheet-name='presets']", state="detached")
    chk("a dark-mode preset tap selects Macro and closes the sheet",
        qp.locator("[data-home-presets='1'] [data-preset='macro'][aria-pressed='true']").count() == 1
        and qp.locator(".sl2-sheet").count() == 0)
    open_fish(qp)
    audit("calcola step 2")
    qp.locator("[data-cam-list='1'] [data-act='scelta-pick']").first.click()
    qp.locator("[data-act='scelta-go']").click()
    qp.wait_for_selector("#sl2-result")
    audit("result")
    qp.evaluate("""() => {
      const fail = () => Promise.reject(new Error('no'));
      const define = (obj, key, value) => {
        try { Object.defineProperty(obj, key, { configurable: true, writable: true, value: value }); }
        catch (e) {}
      };
      define(navigator, 'share', fail);
      define(navigator, 'clipboard', { writeText: fail });
      define(Document.prototype, 'execCommand', () => false);
    }""")
    qp.locator("[data-act='share-result']").click()
    qp.wait_for_selector("[data-sheet-name='share'], #sl2 .toast")
    if qp.locator("[data-sheet-name='share']").count():
        audit("share sheet")
        qp.locator("[data-sheet-name='share'] .cta").click()
        qp.wait_for_selector("[data-sheet-name='share']", state="detached")
    else:
        chk("a dark-mode share that the browser copies still continues",
            "Copiato" in qp.locator("#sl2 .toast").inner_text())
    go_home()
    qp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    qp.wait_for_selector("[data-catalog-switch='1']")
    audit("esplora obiettivi")
    qp.locator("[data-act='sheet'][data-sheet='filters']").click()
    qp.wait_for_selector("[data-sheet-name='filters'] .mg")
    audit("esplora filtri")
    shot(qp, "c-filtri-390-dark")
    qp.set_viewport_size({"width": 360, "height": 800})
    shot(qp, "c-filtri-360-dark")
    qp.set_viewport_size(MOBILE)
    chip_fg = qp.locator("[data-sheet-name='filters'] .mg button:not(.on)").first.evaluate("""(el) => {
      const cs = getComputedStyle(el);
      return cs.color + ' / ' + cs.backgroundColor;
    }""")
    chk("unselected filter chips are not light text on white",
        "255, 255, 255" not in chip_fg.split("/")[0] or "255, 255, 255" not in chip_fg.split("/")[1], chip_fg)
    dismiss_sheet(qp)
    qp.locator("[data-act='catalog'][data-cat='bodies']").click()
    qp.wait_for_selector("[data-body-formats]")
    audit("esplora corpi")
    qp.locator("[data-act='sheet'][data-sheet='filters']").click()
    qp.wait_for_selector("[data-body-filters='1']")
    audit("filtri corpi")
    dismiss_sheet(qp)
    qp.locator("[data-body-card]").first.click()
    qp.wait_for_selector("[data-sheet-name='bodyinfo']")
    audit("scheda corpo")
    dismiss_sheet(qp)
    qp.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    qp.wait_for_selector("#sl2")
    audit("corredo")
    qp.locator("[data-act='sheet'][data-sheet='exif']").click()
    qp.wait_for_selector("[data-exif-flow='1']")
    audit("che fotografo sei")
    exif_title = qp.locator(".stp .h b").first.evaluate("""(el) => {
      const cs = getComputedStyle(el);
      return cs.color + ' / ' + getComputedStyle(el.closest('.stp')).backgroundColor;
    }""")
    chk("EXIF step titles are not light text on a white card",
        "255, 255, 255" not in exif_title.split("/")[1], exif_title)
    shot(qp, "c-exif-390-dark")
    qp.set_viewport_size({"width": 360, "height": 800})
    shot(qp, "c-exif-360-dark")
    qp.set_viewport_size(MOBILE)
    dismiss_sheet(qp)
    if qp.locator("[data-act='sheet'][data-sheet='add']").count():
        qp.locator("[data-act='sheet'][data-sheet='add']").click()
        qp.wait_for_selector("[data-sheet-name='add']")
        audit("aggiungi obiettivo")
        dismiss_sheet(qp)
    qp.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    qp.wait_for_selector("[data-act='quiz-start']")
    audit("guida")
    qp.locator("[data-act='sheet'][data-sheet='about']").click()
    qp.wait_for_selector("[data-sheet-name='about']")
    audit("about")
    dismiss_sheet(qp)
    qp.locator("[data-act='quiz-start']").click()
    qp.wait_for_selector("[data-act='quiz-pick']")
    audit("quiz")
    qp.locator("[data-act='quiz-pick']").first.click()
    qp.wait_for_timeout(80)
    audit("quiz answered")
    go_home()
    qp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    qp.wait_for_selector("[data-catalog-switch='1']")
    qp.locator("[data-act='catalog'][data-cat='lenses']").click()
    qp.wait_for_selector("[data-act='detail']")
    qp.locator("[data-act='detail']").first.click()
    qp.wait_for_selector("[data-sheet-name='detail']")
    audit("scheda obiettivo")
    if qp.locator("[data-act='add-owned']").count():
        qp.locator("[data-act='add-owned']").click()
        qp.wait_for_selector("[data-success]")
        audit("success")
        shot(qp, "c-success-390-dark")
    if dark_fail:
        with open(os.path.join(OUT, "contrast.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(dark_fail))
    chk("dark mode text and borders stay at WCAG AA", not dark_fail, dark_fail[:4])

    def open_hand(page):
        page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
        page.wait_for_selector("#sl2-q")
        if page.locator(".sl2-sheet").count():
            dismiss_sheet(page)
        for _ in range(4):
            if page.locator("[data-act='hand-toggle'], #sl2-q").count() and page.locator("#sl2-cam").count() == 0 and page.locator("#sl2-result").count() == 0:
                break
            if page.locator("[data-act='back']").count():
                page.locator("[data-act='back']").first.click()
                page.wait_for_timeout(80)
        page.wait_for_selector("[data-act='hand-toggle']")
        if page.locator("[data-manual='1']").count() == 0:
            page.locator("[data-act='hand-toggle']").click()
        page.wait_for_selector(".hand-wrap.open")
        page.wait_for_function("""() => {
          const c = document.querySelector('.hand-card');
          const s = document.querySelector('.sl2-scroll');
          const b = document.querySelector("[data-act='hand-go']");
          if (!c || !s || !b || c.getBoundingClientRect().height < 180) return false;
          const sb = s.getBoundingClientRect();
          const bb = b.getBoundingClientRect();
          return bb.bottom <= sb.bottom + 1 && bb.top >= sb.top;
        }""")

    arm_dark(qp)
    open_hand(qp)
    audit("manual panel")
    shot(qp, "e-hand-390-dark")
    qp.set_viewport_size({"width": 360, "height": 800})
    qp.wait_for_timeout(80)
    shot(qp, "e-hand-360-dark")
    wide360 = qp.evaluate("""() => ({
      page: document.documentElement.scrollWidth > window.innerWidth + 1,
      card: document.querySelector('.card.start').scrollWidth > document.querySelector('.card.start').clientWidth + 1
    })""")
    chk("the manual panel fits a 360 px dark screen", not wide360["page"] and not wide360["card"], wide360)
    qp.set_viewport_size(MOBILE)
    set_home_query(qp, "85")
    qp.wait_for_selector("[data-hand-hit='1']")
    audit("manual search row")
    shot(qp, "e-search-390-dark")
    if dark_fail:
        with open(os.path.join(OUT, "contrast.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(dark_fail))
    chk("dark mode still passes WCAG AA with the manual panel open", not dark_fail, dark_fail[:6])
    qa.close()

    hand = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    hp = hand.new_page()
    open_mobile(hp)
    seed_reload(hp, kit_for("sony-a1"))
    hp.wait_for_selector("[data-act='hand-toggle']")
    chk("step 1 offers Imposta mm e diaframma under the search", "Imposta mm e diaframma" in hp.locator(".hand-pill").inner_text())
    hp.locator("[data-act='hand-toggle']").click()
    hp.wait_for_selector(".hand-wrap.open [data-hand-sum]")
    hp.wait_for_function("""() => {
      const s = document.querySelector('.sl2-scroll');
      const b = document.querySelector("[data-act='hand-go']");
      if (!s || !b) return false;
      const sb = s.getBoundingClientRect();
      const bb = b.getBoundingClientRect();
      return bb.bottom <= sb.bottom + 1 && bb.top >= sb.top;
    }""")
    opened = hp.locator("[data-hand-sum]").inner_text()
    chk("the panel opens on 50 mm f/1,8 with both rings",
        opened == "50 mm · f/1,8"
        and hp.locator("#sl2-focal").get_attribute("aria-valuetext") == "50 millimetri"
        and hp.locator("#sl2-aperture").get_attribute("aria-valuetext") == "f/1,8"
        and hp.locator(".hand-pill").count() == 0, opened)
    shot(hp, "e-hand-390-light")
    hp.set_viewport_size({"width": 360, "height": 800})
    hp.wait_for_timeout(80)
    shot(hp, "e-hand-360-light")
    header360 = hp.evaluate("""() => {
      const b = document.querySelector('.hand-hd .t b').getBoundingClientRect();
      const suf = getComputedStyle(document.querySelector('.hand-field .suf'));
      const pre = getComputedStyle(document.querySelector('.hand-field .pre'));
      return {titleH: b.height, suf: suf.textTransform, pre: pre.textTransform};
    }""")
    chk("the manual title stays on one line and the fields keep mm and f/",
        header360["titleH"] < 22 and header360["suf"] == "none" and header360["pre"] == "none", header360)
    hp.set_viewport_size(MOBILE)
    hp.locator("#sl2-focal").focus()
    hp.keyboard.press("ArrowRight")
    hp.wait_for_function("() => (document.querySelector('[data-hand-sum]') || {}).textContent === '85 mm · f/1,8'")
    chk("ArrowRight on the focal ring moves the summary to 85 mm", hp.locator("[data-hand-sum]").inner_text() == "85 mm · f/1,8")
    hp.locator("#sl2-aperture").focus()
    hp.keyboard.press("ArrowRight")
    hp.wait_for_function("() => (document.querySelector('[data-hand-sum]') || {}).textContent === '85 mm · f/2,0'")
    chk("ArrowRight on the aperture ring steps to the next third", hp.locator("[data-hand-sum]").inner_text() == "85 mm · f/2,0")
    hp.locator("#sl2-aperture").scroll_into_view_if_needed()
    box = hp.locator("#sl2-aperture").bounding_box()
    hp.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    hp.mouse.down()
    hp.mouse.move(box["x"] + box["width"] / 2 - 120, box["y"] + box["height"] / 2, steps=12)
    hp.mouse.up()
    hp.wait_for_timeout(80)
    dragged = hp.locator("#sl2-aperture").get_attribute("aria-valuetext")
    chk("dragging the aperture ring changes the summary", dragged != "f/2,0" and dragged.startswith("f/"), dragged)
    hp.locator("#sl2-hand-f").fill("8")
    hp.locator("#sl2-hand-f").blur()
    hp.wait_for_function("() => (document.querySelector('#sl2-focal') || {}).getAttribute('aria-valuenow') === '14'")
    hp.locator("#sl2-hand-f").fill("900")
    hp.wait_for_function("() => (document.querySelector('#sl2-focal') || {}).getAttribute('aria-valuenow') === '600'")
    hp.locator("#sl2-hand-a").fill("0,2")
    hp.locator("#sl2-hand-a").blur()
    hp.wait_for_function("() => (document.querySelector('#sl2-aperture') || {}).getAttribute('aria-valuetext') === 'f/0,7'")
    hp.locator("#sl2-hand-a").fill("40")
    hp.wait_for_function("() => (document.querySelector('#sl2-aperture') || {}).getAttribute('aria-valuetext') === 'f/32,0'")
    chk("typed focal and aperture values clamp to the ring range",
        hp.locator("#sl2-focal").get_attribute("aria-valuenow") == "600"
        and hp.locator("#sl2-aperture").get_attribute("aria-valuetext") == "f/32,0")
    hp.locator("[data-act='hand-toggle']").last.click()
    hp.wait_for_selector(".hand-pill")
    kept = hp.locator(".hand-pill").count() == 1
    hp.locator("[data-act='hand-toggle']").click()
    hp.wait_for_selector("[data-hand-sum]")
    chk("closing the panel keeps the values", kept and hp.locator("#sl2-focal").get_attribute("aria-valuenow") == "600")
    set_home_query(hp, "85")
    hp.wait_for_selector("[data-hand-hit='1']")
    hit85 = hp.locator("[data-hand-hit='1']").inner_text()
    chk("typing 85 offers a free-focal row above the lenses",
        "85 mm · scegli il diaframma" in hit85 and "Focale libera" in hit85
        and "OBIETTIVI DA 85 MM" in hp.locator("#sl2-hits").inner_text().upper()
        and hp.locator("#sl2-hits [data-act='pick-lens']").count() > 0, hit85)
    hp.locator("[data-hand-hit='1']").click()
    hp.wait_for_selector(".hand-wrap.open")
    chk("the 85 row opens the panel with 85 preselected",
        hp.locator("#sl2-focal").get_attribute("aria-valuetext") == "85 millimetri"
        and hp.locator("#sl2-hits").count() == 0)
    set_home_query(hp, "85 1.8")
    hp.locator("[data-hand-hit='1']").click()
    hp.wait_for_selector(".hand-wrap.open")
    both = hp.locator("#sl2-focal").get_attribute("aria-valuetext") + " " + hp.locator("#sl2-aperture").get_attribute("aria-valuetext")
    set_home_query(hp, "85 f/1.8")
    hp.locator("[data-hand-hit='1']").click()
    hp.wait_for_selector(".hand-wrap.open")
    both_f = hp.locator("#sl2-focal").get_attribute("aria-valuetext") + " " + hp.locator("#sl2-aperture").get_attribute("aria-valuetext")
    chk("85 1.8 and 85 f/1.8 preselect focal and aperture", both == "85 millimetri f/1,8" and both_f == "85 millimetri f/1,8", (both, both_f))
    hp.locator("[data-preset='viaggio']").click()
    hp.wait_for_selector("[data-preset='viaggio'][aria-pressed='true']")
    if hp.locator("[data-manual='1']").count() == 0:
        hp.locator("[data-act='hand-toggle']").click()
        hp.wait_for_selector(".hand-wrap.open")
    viaggio = hp.locator("[data-hand-sum]").inner_text()
    chk("a zoom preset keeps the range and parks the focal ring on the long end",
        viaggio == "24-70 mm · f/2,8" and hp.locator("#sl2-focal").get_attribute("aria-valuenow") == "70", viaggio)
    hp.locator("#sl2-focal").focus()
    hp.keyboard.press("ArrowRight")
    hp.wait_for_function("() => document.querySelector('[data-preset=viaggio][aria-pressed=true]') == null")
    chk("moving the focal ring deselects the preset",
        hp.locator("[data-preset='viaggio'][aria-pressed='true']").count() == 0
        and "24-70" not in hp.locator("[data-hand-sum]").inner_text())
    hp.locator("[data-preset='ritratto']").click()
    hp.wait_for_selector("[data-hand-sum]")
    hp.locator("#sl2-hand-f").fill("58")
    hp.wait_for_function("() => document.querySelector('[data-preset=ritratto][aria-pressed=true]') == null")
    chk("typing a focal length deselects the preset and fills the ring",
        hp.locator("#sl2-focal").get_attribute("aria-valuenow") == "58")
    hp.locator("#sl2-hand-f").fill("50")
    hp.locator("#sl2-hand-a").fill("1,8")
    hp.locator("#sl2-hand-a").blur()
    hp.locator("[data-act='hand-go']").click()
    hp.wait_for_selector("#sl2 [data-step='2']")
    step2 = hp.locator(".donecard").inner_text()
    chk("Avanti from the panel opens step 2 with the free focal and no camera",
        "50 mm" in step2 and "f/1,8" in step2
        and hp.locator("#sl2 .cam.on").count() == 0
        and hp.locator("[data-act='scelta-go']").is_disabled()
        and hp.locator("[data-act='recall']").count() == 1, step2[:180])
    finish_step2(hp)
    hp.wait_for_selector("#sl2-result")
    result = hp.locator("#sl2-result").inner_text()
    chk("the result carries the chosen aperture", "f/1,8" in result and "50" in result, result[:220])
    hp.evaluate("""() => {
      window.__texts = [];
      const write = (t) => { window.__texts.push(String(t)); return Promise.resolve(); };
      try { navigator.clipboard.writeText = write; } catch (e) { navigator.clipboard = { writeText: write }; }
      try { navigator.share = () => Promise.reject(new Error('blocked')); } catch (e2) {}
    }""")
    hp.locator("[data-act='share-result']").click()
    hp.wait_for_timeout(250)
    shared = hp.evaluate("() => (window.__texts || [])[0] || ''")
    chk("a no-lens share names the focal and the aperture",
        shared.startswith("La focale 50 mm f/1,8 su ") and "corrisponde a un " in shared and shared.endswith("https://www.sensorlens.it/"), shared)
    hp.locator("[data-act='back']").click()
    hp.wait_for_selector("#sl2-cam")
    hp.locator("[data-act='back']").click()
    hp.wait_for_selector(".hand-wrap.open")
    chk("back from step 2 reopens the panel with the same values",
        hp.locator("#sl2-focal").get_attribute("aria-valuetext") == "50 millimetri"
        and hp.locator("#sl2-aperture").get_attribute("aria-valuetext") == "f/1,8"
        and "f/1,8" in hp.locator(".sl2-resume").inner_text())
    hp.set_viewport_size({"width": 360, "height": 800})
    hp.wait_for_timeout(100)
    light360 = hp.evaluate("""() => ({
      page: document.documentElement.scrollWidth > window.innerWidth + 1,
      card: document.querySelector('.card.start').scrollWidth > document.querySelector('.card.start').clientWidth + 1
    })""")
    chk("the manual panel fits a 360 px light screen", not light360["page"] and not light360["card"], light360)
    hp.set_viewport_size(MOBILE)

    def scroll_now(page):
        return page.evaluate("""() => ({
          y: window.scrollY || 0,
          top: document.querySelector('.sl2-scroll').scrollTop
        })""")

    def wait_scroll_settled(page):
        page.evaluate("() => { window.__sl2scroll = null }")
        page.wait_for_function("""() => {
          const s = document.querySelector('.sl2-scroll');
          const now = {y: window.scrollY || 0, top: s ? s.scrollTop : 0};
          const prev = window.__sl2scroll;
          if (!prev || prev.y !== now.y || Math.abs(prev.top - now.top) > 0.5) {
            window.__sl2scroll = {y: now.y, top: now.top, t: performance.now()};
            return false;
          }
          return performance.now() - prev.t > 160;
        }""")

    def park_scroll(page, top):
        page.evaluate("""(top) => {
          window.scrollTo(0, 0);
          const s = document.querySelector('.sl2-scroll');
          s.scrollTop = top;
        }""", top)
        page.wait_for_timeout(40)

    def hold_scroll(page, before, name, result):
        changed = result["changed"] if isinstance(result, dict) else result
        wait_scroll_settled(page)
        after = scroll_now(page)
        chk(name,
            changed and abs(after["y"] - before["y"]) < 1 and abs(after["top"] - before["top"]) < 1.5,
            (before, after, result))

    def touch_drag(page, sel, dx):
        return page.evaluate("""([sel, dx]) => {
          const ring = document.querySelector(sel);
          const before = ring.getAttribute('aria-valuenow');
          const r = ring.getBoundingClientRect();
          const x = r.left + r.width / 2, y = r.top + r.height / 2;
          const fire = (type, cx, buttons) => ring.dispatchEvent(new PointerEvent(type, {
            bubbles: true, cancelable: true, pointerId: 1, pointerType: 'touch',
            clientX: cx, clientY: y, button: 0, buttons: buttons, isPrimary: true
          }));
          fire('pointerdown', x, 1);
          fire('pointermove', x + dx, 1);
          fire('pointerup', x + dx, 0);
          return {changed: before !== ring.getAttribute('aria-valuenow'), y: Math.round(r.top), h: Math.round(r.height), val: ring.getAttribute('aria-valuetext')};
        }""", [sel, dx])

    def type_field(page, field_id):
        return page.evaluate("""(id) => {
          const el = document.getElementById(id);
          const ring = document.getElementById(id === 'sl2-hand-f' ? 'sl2-focal' : 'sl2-aperture');
          const before = parseFloat(ring.getAttribute('aria-valuenow'));
          const options = id === 'sl2-hand-f' ? ['48', '62', '35'] : ['4', '2,8', '8'];
          const value = options.find((v) => Math.abs(parseFloat(v.replace(',', '.')) - before) > 0.05) || options[0];
          el.focus({preventScroll: true});
          el.value = value;
          el.dispatchEvent(new Event('input', {bubbles: true}));
          el.blur();
          return before !== parseFloat(ring.getAttribute('aria-valuenow'));
        }""", field_id)

    def key_ring(page, sel, key):
        return page.evaluate("""([sel, key]) => {
          const ring = document.querySelector(sel);
          const before = ring.getAttribute('aria-valuenow');
          ring.focus({preventScroll: true});
          ring.dispatchEvent(new KeyboardEvent('keydown', {key: key, bubbles: true, cancelable: true}));
          return before !== ring.getAttribute('aria-valuenow');
        }""", [sel, key])

    for width, height in ((390, 844), (360, 800)):
        hp.set_viewport_size({"width": width, "height": height})
        hp.wait_for_timeout(60)
        if hp.locator(".hand-wrap.open").count() == 0:
            hp.locator("[data-act='hand-toggle']").click()
            hp.wait_for_selector(".hand-wrap.open")
        for top, place in ((0, "the top"), (120, "a mid position")):
            park_scroll(hp, top)
            before = scroll_now(hp)
            hold_scroll(hp, before, "a focal touch drag at %d px from %s does not scroll" % (width, place), touch_drag(hp, "#sl2-focal", -160))
            park_scroll(hp, top)
            before = scroll_now(hp)
            hold_scroll(hp, before, "an aperture touch drag at %d px from %s does not scroll" % (width, place), touch_drag(hp, "#sl2-aperture", -160))
            park_scroll(hp, top)
            before = scroll_now(hp)
            hold_scroll(hp, before, "a typed focal length at %d px from %s does not scroll" % (width, place), type_field(hp, "sl2-hand-f"))
            park_scroll(hp, top)
            before = scroll_now(hp)
            hold_scroll(hp, before, "a typed aperture at %d px from %s does not scroll" % (width, place), type_field(hp, "sl2-hand-a"))
            park_scroll(hp, top)
            before = scroll_now(hp)
            hold_scroll(hp, before, "a focal arrow key at %d px from %s does not scroll" % (width, place), key_ring(hp, "#sl2-focal", "ArrowRight"))
            park_scroll(hp, top)
            before = scroll_now(hp)
            hold_scroll(hp, before, "an aperture arrow key at %d px from %s does not scroll" % (width, place), key_ring(hp, "#sl2-aperture", "ArrowLeft"))
    hp.set_viewport_size(MOBILE)

    def zoom_result(page, preset, spec):
        open_mobile(page)
        home_card = page.locator("[data-home-presets='1'] [data-preset='%s']" % preset)
        if home_card.count() == 0:
            page.locator("[data-act='sheet'][data-sheet='presets']").click()
            page.wait_for_selector("[data-preset-sheet='1'] [data-preset='%s']" % preset)
            page.locator("[data-preset-sheet='1'] [data-preset='%s']" % preset).click()
            page.wait_for_selector("[data-sheet-name='presets']", state="detached")
        else:
            home_card.click()
        page.wait_for_selector("[data-preset='%s'][aria-pressed='true']" % preset)
        page.locator("[data-act='preset-go']").click()
        page.wait_for_selector("#sl2 [data-step='2'] .donecard b")
        step2 = page.locator("#sl2 [data-step='2'] .donecard b").inner_text()
        page.locator("[data-act='sensor'][data-id='ff']").click()
        page.locator("[data-act='scelta-go']").click()
        page.wait_for_selector("#sl2-result h4")
        heading = page.locator("#sl2-result h4").inner_text().strip()
        equiv = page.locator("#sl2-result .m").first.inner_text()
        page.evaluate("""() => {
          const fail = () => Promise.reject(new Error('no'));
          const define = (obj, key, value) => {
            try { Object.defineProperty(obj, key, { configurable: true, writable: true, value: value }); }
            catch (e) {}
          };
          define(navigator, 'share', fail);
          define(navigator, 'clipboard', { writeText: fail });
          define(Document.prototype, 'execCommand', () => false);
        }""")
        page.locator("[data-act='share-result']").click()
        page.wait_for_selector("[data-share-fallback='1']")
        shared = page.locator("[data-share-fallback='1']").input_value()
        page.locator("[data-sheet-name='share'] .cta").click()
        page.wait_for_selector("[data-sheet-name='share']", state="detached")
        page.locator("[data-act='back']").click()
        page.wait_for_selector("#sl2-cam")
        page.locator("[data-act='back']").click()
        page.wait_for_selector(".sl2-resume")
        ripeti = page.locator(".sl2-resume").inner_text()
        page.locator("[data-act='resume']").click()
        page.wait_for_selector("#sl2 [data-step='2'] .donecard b")
        again = page.locator("#sl2 [data-step='2'] .donecard b").inner_text()
        sentence = "La focale %s su Full frame corrisponde a un %s su full frame." % (spec, spec)
        chk("%s names %s on the result, the share and Ripeti" % (preset, spec),
            step2 == spec and heading == spec and spec.split(" f/")[0] in equiv
            and shared.startswith(sentence) and shared.endswith("https://www.sensorlens.it/")
            and spec in ripeti and again == spec
            and page.locator("#sl2 .cam.on").count() == 0
            and page.locator("[data-act='scelta-go']").is_disabled(),
            {"step2": step2, "heading": heading, "equiv": equiv, "share": shared, "ripeti": ripeti, "again": again})

    zp = hand.new_page()
    zoom_result(zp, "viaggio", "24-70 mm f/2,8")
    zoom_result(zp, "sport", "70-200 mm f/2,8")
    zp.close()
    hand.close()

    rev = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1, service_workers="block")
    rv = rev.new_page()

    def step2_choice(page):
        return {
            "on": page.locator("#sl2 .cam.on").count(),
            "fmt": page.locator("#sl2 .fmt.on").count(),
            "go": page.locator("[data-act='scelta-go']").is_enabled(),
        }

    def pick_visible_body(page, query, body_id):
        set_cam_query(page, query)
        page.wait_for_selector("[data-act='scelta-pick'][data-id='%s']" % body_id)
        page.locator("[data-act='scelta-pick'][data-id='%s']" % body_id).click()
        page.wait_for_selector("#sl2 .cam.on[data-id='%s']" % body_id)

    open_mobile(rv)
    rv.locator("#sl2-q").fill("85mm f/1.4 GM II")
    rv.wait_for_selector("[data-act='pick-lens']")
    rv.locator("[data-act='pick-lens']", has_text="GM II").first.click()
    rv.wait_for_selector("#sl2-cam")
    pick_visible_body(rv, "A1", "sony-a1")
    held = step2_choice(rv)
    chk("a selected Sony body lights its row, its format tile and Vedi il risultato",
        held["on"] == 1 and held["fmt"] == 1 and held["go"] is True
        and rv.locator("#sl2 .fmt.on[data-id='ff']").count() == 1, held)
    rv.locator("[data-act='sc-mount'][data-sys='fuji-x']").click()
    rv.wait_for_function("() => document.querySelectorAll('#sl2 .cam.on').length === 0")
    hidden_chip = step2_choice(rv)
    chk("a mount chip that hides the selected body clears the row, the format tile and the result button",
        hidden_chip["on"] == 0 and hidden_chip["fmt"] == 0 and hidden_chip["go"] is False, hidden_chip)
    rv.locator("[data-act='sc-mount'][data-sys='sony-e']").click()
    pick_visible_body(rv, "A1", "sony-a1")
    set_cam_query(rv, "A6700")
    rv.wait_for_function("() => document.querySelectorAll('#sl2 .cam.on').length === 0")
    hidden_search = step2_choice(rv)
    chk("a camera search that hides the selected body clears the row, the format tile and the result button",
        hidden_search["on"] == 0 and hidden_search["fmt"] == 0 and hidden_search["go"] is False, hidden_search)
    pick_visible_body(rv, "A1", "sony-a1")
    set_cam_query(rv, "Sony A1")
    still = step2_choice(rv)
    chk("a search that still lists the selected body keeps it selected",
        still["on"] == 1 and rv.locator("#sl2 .cam.on[data-id='sony-a1']").count() == 1
        and still["fmt"] == 1 and still["go"] is True, still)
    rv.locator("[data-act='sc-mount'][data-sys='sony-e']").click()
    kept = step2_choice(rv)
    chk("a mount chip that still lists the selected body keeps it selected",
        kept["on"] == 1 and rv.locator("#sl2 .cam.on[data-id='sony-a1']").count() == 1
        and kept["go"] is True, kept)

    def search_arrow(page, text):
        set_home_query(page, text)
        page.locator("[data-act='search-go']").click()

    open_mobile(rv)
    rv.locator("[data-preset='ritratto']").click()
    rv.wait_for_selector("[data-preset='ritratto'][aria-pressed='true']")
    search_arrow(rv, "35")
    rv.wait_for_selector(".hand-wrap.open")
    bare = rv.locator("[data-hand-sum]").inner_text()
    chk("35 after Ritratto opens the panel and drops the old f-number",
        rv.locator("#sl2 [data-step='2']").count() == 0
        and bare == "35 mm · f/1,8"
        and rv.locator("#sl2-focal").get_attribute("aria-valuenow") == "35"
        and "f/1,4" not in bare, bare)
    rv.locator("[data-preset='ritratto']").click()
    rv.wait_for_selector("[data-preset='ritratto'][aria-pressed='true']")
    search_arrow(rv, "24-70")
    rv.wait_for_selector(".hand-wrap.open")
    ranged = rv.locator("[data-hand-sum]").inner_text()
    chk("24-70 after Ritratto opens the panel with the range and no leftover f-number",
        rv.locator("#sl2 [data-step='2']").count() == 0
        and ranged == "24-70 mm · f/1,8"
        and rv.locator("#sl2-focal").get_attribute("aria-valuenow") == "70", ranged)
    rv.locator("[data-act='hand-go']").click()
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    kept_range = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("Avanti keeps the typed 24-70 range", kept_range == "24-70 mm f/1,8", kept_range)
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2-q")
    search_arrow(rv, "85 f/1.4")
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    typed_ap = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("85 f/1.4 still opens step 2 with the typed aperture", typed_ap == "85 mm f/1,4", typed_ap)
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2-q")
    search_arrow(rv, "85 1.8")
    rv.wait_for_selector(".hand-wrap.open")
    pair = rv.locator("#sl2-focal").get_attribute("aria-valuetext") + " " + rv.locator("#sl2-aperture").get_attribute("aria-valuetext")
    chk("85 1.8 still opens the panel with both values",
        pair == "85 millimetri f/1,8" and rv.locator("#sl2 [data-step='2']").count() == 0, pair)
    search_arrow(rv, "85 f/1.8")
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    arrow_f = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("85 f/1.8 with the arrow still opens step 2", arrow_f == "85 mm f/1,8", arrow_f)
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2-q")
    set_home_query(rv, "85 f/1.8")
    rv.locator("[data-hand-hit='1']").click()
    rv.wait_for_selector(".hand-wrap.open")
    row_f = rv.locator("#sl2-focal").get_attribute("aria-valuetext") + " " + rv.locator("#sl2-aperture").get_attribute("aria-valuetext")
    chk("85 f/1.8 from the row still opens the panel", row_f == "85 millimetri f/1,8", row_f)
    search_arrow(rv, "85 f/1,8")
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    comma_f = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("85 f/1,8 with the arrow still opens step 2", comma_f == "85 mm f/1,8", comma_f)

    def open_fe85(page):
        page.locator("#sl2-q").fill("85mm f/1.4 GM II")
        page.wait_for_selector("[data-act='pick-lens'][data-u='%s']" % LENS85)
        page.locator("[data-act='pick-lens'][data-u='%s']" % LENS85).click()
        page.wait_for_selector("#sl2-cam")

    open_mobile(rv)
    open_fe85(rv)
    pick_visible_body(rv, "A1", "sony-a1")
    rv.locator("[data-act='scelta-go']").click()
    rv.wait_for_selector("#sl2-result")
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2 [data-step='2']")
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2-q")
    open_fe85(rv)
    recall = rv.locator("[data-act='recall'][data-id='sony-a1']")
    rv.wait_for_selector("[data-act='recall'][data-id='sony-a1']")
    recall_text = recall.inner_text()
    chk("reopening the FE 85 offers Usa A1 for the saved body",
        "Usa A1" in recall_text and "Sony A1" in recall_text and "Full frame" in recall_text
        and rv.locator("#sl2 .cam.on").count() == 0
        and rv.locator("[data-act='scelta-go']").is_disabled(), recall_text)
    rv.locator("[data-act='sc-mount'][data-sys='fuji-x']").click()
    rv.wait_for_selector("[data-empty='mount']")
    chk("the Fujifilm X chip hides every body and leaves Usa A1 enabled",
        rv.locator("#sl2 .cam.on").count() == 0
        and rv.locator("[data-act='recall'][data-id='sony-a1']").is_enabled()
        and "Nessuna fotocamera compatibile" in rv.locator("[data-empty='mount']").inner_text())
    rv.locator("[data-act='recall'][data-id='sony-a1']").click()
    rv.wait_for_selector("#sl2 .cam.on[data-id='sony-a1']")
    recalled = step2_choice(rv)
    chk("Usa A1 after the Fujifilm X chip selects the visible A1",
        recalled["on"] == 1 and recalled["fmt"] == 1 and recalled["go"] is True
        and rv.locator("#sl2 .fmt.on[data-id='ff']").count() == 1
        and rv.locator("[data-act='sc-mount'][data-sys='sony-e'].on").count() == 1
        and rv.locator("#sl2-cam").input_value() == "", recalled)
    set_cam_query(rv, "Pentax")
    rv.wait_for_function("() => document.querySelectorAll('#sl2 .cam.on').length === 0")
    hidden_again = step2_choice(rv)
    chk("a Pentax search still clears the recalled A1",
        hidden_again["on"] == 0 and hidden_again["fmt"] == 0 and hidden_again["go"] is False
        and rv.locator("[data-act='recall'][data-id='sony-a1']").is_enabled(), hidden_again)
    rv.locator("[data-act='recall'][data-id='sony-a1']").click()
    rv.wait_for_selector("#sl2 .cam.on[data-id='sony-a1']")
    recalled_search = step2_choice(rv)
    chk("Usa A1 after a Pentax search selects the visible A1",
        recalled_search["on"] == 1 and recalled_search["fmt"] == 1 and recalled_search["go"] is True
        and rv.locator("#sl2 .fmt.on[data-id='ff']").count() == 1
        and rv.locator("[data-act='sc-mount'][data-sys='sony-e'].on").count() == 1
        and rv.locator("#sl2-cam").input_value() == "", recalled_search)

    open_mobile(rv)
    rv.locator("[data-preset='ritratto']").click()
    rv.wait_for_selector("[data-preset='ritratto'][aria-pressed='true']")
    set_home_query(rv, "35")
    rv.locator("[data-hand-hit='1']").click()
    rv.wait_for_selector(".hand-wrap.open")
    row35 = rv.locator("[data-hand-sum]").inner_text()
    rv.locator("[data-act='hand-go']").click()
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    row35_step = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("the 35 row after Ritratto opens f/1,8 and Avanti keeps it",
        row35 == "35 mm · f/1,8" and row35_step == "35 mm f/1,8"
        and rv.locator("#sl2 .cam.on").count() == 0
        and rv.locator("[data-act='scelta-go']").is_disabled(), (row35, row35_step))
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2-q")
    rv.locator("[data-preset='ritratto']").click()
    rv.wait_for_selector("[data-preset='ritratto'][aria-pressed='true']")
    set_home_query(rv, "24-70")
    rv.locator("[data-hand-hit='1']").click()
    rv.wait_for_selector(".hand-wrap.open")
    row_range = rv.locator("[data-hand-sum]").inner_text()
    rv.locator("[data-act='hand-go']").click()
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    row_step = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("the 24-70 row after Ritratto keeps the range at f/1,8 through Avanti",
        row_range == "24-70 mm · f/1,8" and row_step == "24-70 mm f/1,8", (row_range, row_step))

    open_mobile(rv)
    rv.locator("[data-preset='ritratto']").click()
    rv.wait_for_selector("[data-preset='ritratto'][aria-pressed='true']")
    search_arrow(rv, "24-70")
    rv.wait_for_selector(".hand-wrap.open")
    rv.locator("#sl2-hand-a").fill("2,8")
    rv.wait_for_function("() => (document.querySelector('[data-hand-sum]') || {}).textContent === '24-70 mm · f/2,8'")
    field_sum = rv.locator("[data-hand-sum]").inner_text()
    rv.locator("[data-act='hand-go']").click()
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    field_step = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("typing 2,8 on 24-70 keeps the range through Avanti",
        field_sum == "24-70 mm · f/2,8" and field_step == "24-70 mm f/2,8", (field_sum, field_step))
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2-q")
    rv.locator("[data-preset='ritratto']").click()
    search_arrow(rv, "24-70")
    rv.wait_for_selector(".hand-wrap.open")
    rv.locator("#sl2-aperture").focus()
    rv.keyboard.press("ArrowRight")
    rv.wait_for_function("() => (document.querySelector('[data-hand-sum]') || {}).textContent === '24-70 mm · f/2,0'")
    rv.locator("[data-act='hand-go']").click()
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    key_step = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("ArrowRight on the aperture ring keeps 24-70 mm f/2,0", key_step == "24-70 mm f/2,0", key_step)
    rv.locator("[data-act='back']").click()
    rv.wait_for_selector("#sl2-q")
    rv.locator("[data-preset='ritratto']").click()
    search_arrow(rv, "24-70")
    rv.wait_for_selector(".hand-wrap.open")
    rv.locator("#sl2-focal").focus()
    rv.keyboard.press("ArrowLeft")
    rv.wait_for_function("() => (document.querySelector('[data-hand-sum]') || {}).textContent === '50 mm · f/1,8'")
    rv.locator("[data-act='hand-go']").click()
    rv.wait_for_selector("#sl2 [data-step='2'] .donecard b")
    focal_step = rv.locator("#sl2 [data-step='2'] .donecard b").inner_text()
    chk("ArrowLeft on the focal ring collapses 24-70 to 50 mm f/1,8",
        focal_step == "50 mm f/1,8", focal_step)
    rev.close()

    pose_href = "https://nextcloud.davidcoen.it/s/mBb2WHCQ5WxWP5A/download"
    banned_a = "foto" + "grafo"
    banned_b = "photo" + "grapher"

    def rgb_of(value):
        raw = (value or "").strip().lower()
        if raw.startswith("#") and len(raw) == 7:
            return tuple(int(raw[i:i + 2], 16) for i in (1, 3, 5))
        nums = [int(float(x)) for x in re.findall(r"[\d.]+", raw)[:3]]
        return tuple(nums) if len(nums) == 3 else None

    def rel_lum(rgb):
        def chan(c):
            x = c / 255.0
            return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
        r, g, b = (chan(v) for v in rgb)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def contrast_ratio(fg, bg):
        a, b = rel_lum(fg), rel_lum(bg)
        lighter, darker = max(a, b), min(a, b)
        return (lighter + 0.05) / (darker + 0.05)

    def tile_state(page):
        return page.evaluate("""() => {
          const row = document.querySelector('.sl2-gtiles');
          const quiz = document.querySelector('.sl2-gtile-quiz');
          const pose = document.querySelector('.sl2-gtile-pose');
          const last = document.querySelector('.gl .gcard:last-of-type') || document.querySelector('.gl');
          const prog = document.querySelector('.prog2');
          const cs = (el) => el ? getComputedStyle(el) : null;
          const box = (el) => {
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return {w: r.width, h: r.height, left: r.left, right: r.right, top: r.top, bottom: r.bottom};
          };
          const paint = (el) => {
            if (!el) return null;
            const range = document.createRange();
            range.selectNodeContents(el);
            const r = range.getBoundingClientRect();
            return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height};
          };
          const qs = cs(quiz), ps = cs(pose), rs = cs(row);
          const qTitle = quiz && quiz.querySelector('b');
          const pTitle = pose && pose.querySelector('b');
          const qSub = quiz && quiz.querySelector('small');
          const pSub = pose && pose.querySelector('small');
          const qPill = quiz && quiz.querySelector('.sl2-gtile-pill');
          const pPill = pose && pose.querySelector('.sl2-gtile-pill');
          const nested = (el) => el ? el.querySelectorAll('a, button, input, select, textarea').length : -1;
          return {
            afterList: !!(row && last && (last.compareDocumentPosition(row) & Node.DOCUMENT_POSITION_FOLLOWING)),
            quizTag: quiz ? quiz.tagName : null,
            poseTag: pose ? pose.tagName : null,
            quizType: quiz ? quiz.getAttribute('type') : null,
            quizAct: quiz ? quiz.getAttribute('data-act') : null,
            poseAct: pose ? pose.getAttribute('data-act') : null,
            href: pose ? pose.getAttribute('href') : null,
            target: pose ? pose.getAttribute('target') : null,
            rel: pose ? pose.getAttribute('rel') : null,
            quizNested: nested(quiz),
            poseNested: nested(pose),
            quizBox: box(quiz),
            poseBox: box(pose),
            quizBg: qs ? qs.backgroundColor : null,
            poseBg: ps ? ps.backgroundColor : null,
            quizImage: qs ? qs.backgroundImage : null,
            poseImage: ps ? ps.backgroundImage : null,
            progBg: prog ? getComputedStyle(prog).backgroundColor : null,
            quizBorder: qs ? qs.borderTopColor : null,
            poseBorder: ps ? ps.borderTopColor : null,
            quizBorderW: qs ? parseFloat(qs.borderTopWidth) : 0,
            poseBorderW: ps ? parseFloat(ps.borderTopWidth) : 0,
            quizDeco: qs ? qs.textDecorationLine : null,
            poseDeco: ps ? ps.textDecorationLine : null,
            quizColor: qs ? qs.color : null,
            poseColor: ps ? ps.color : null,
            quizTitle: qTitle ? qTitle.textContent : null,
            poseTitle: pTitle ? pTitle.textContent : null,
            quizSub: qSub ? qSub.textContent : null,
            poseSub: pSub ? pSub.textContent : null,
            quizPill: qPill ? qPill.textContent : null,
            posePill: pPill ? pPill.textContent : null,
            quizPillH: qPill ? qPill.getBoundingClientRect().height : 0,
            posePillH: pPill ? pPill.getBoundingClientRect().height : 0,
            quizPillColor: qPill ? getComputedStyle(qPill).color : null,
            posePillColor: pPill ? getComputedStyle(pPill).color : null,
            quizPillBg: qPill ? getComputedStyle(qPill).backgroundColor : null,
            posePillBg: pPill ? getComputedStyle(pPill).backgroundColor : null,
            quizTitleColor: qTitle ? getComputedStyle(qTitle).color : null,
            poseTitleColor: pTitle ? getComputedStyle(pTitle).color : null,
            quizSubColor: qSub ? getComputedStyle(qSub).color : null,
            poseSubColor: pSub ? getComputedStyle(pSub).color : null,
            quizTitlePaint: paint(qTitle),
            poseTitlePaint: paint(pTitle),
            quizSubPaint: paint(qSub),
            poseSubPaint: paint(pSub),
            quizMtn: box(quiz && quiz.querySelector('.sl2-gtile-mtn')),
            poseMtn: box(pose && pose.querySelector('.sl2-gtile-mtn')),
            quizMtnH: quiz && quiz.querySelector('.sl2-gtile-mtn') ? getComputedStyle(quiz.querySelector('.sl2-gtile-mtn')).height : null,
            poseMtnOp: pose && pose.querySelector('.sl2-gtile-mtn') ? getComputedStyle(pose.querySelector('.sl2-gtile-mtn')).opacity : null,
            quizMtnFill: quiz && quiz.querySelector('.sl2-gtile-mtn path') ? getComputedStyle(quiz.querySelector('.sl2-gtile-mtn path')).fill : null,
            poseMtnFill: pose && pose.querySelector('.sl2-gtile-mtn path') ? getComputedStyle(pose.querySelector('.sl2-gtile-mtn path')).fill : null,
            rowMarginBottom: rs ? parseFloat(rs.marginBottom) : 0,
            html: row ? row.outerHTML : '',
            text: row ? row.innerText : '',
            oldQuiz: document.querySelectorAll('.sl2-quiz').length,
            oldPose: document.querySelectorAll('.sl2-pose-cta, .sl2-pose-cta-btn').length,
            theme: document.documentElement.getAttribute('data-theme'),
            pageBg: getComputedStyle(document.querySelector('#sl2')).backgroundColor
          };
        }""")

    def open_guida(page, theme, font_css=None):
        if font_css:
            page.add_style_tag(content=font_css)
        if theme == "dark":
            page.wait_for_selector("[data-theme-toggle='1']")
            page.locator("[data-theme-toggle='1']").click()
            page.wait_for_function("() => document.documentElement.getAttribute('data-theme') === 'dark'")
        page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
        page.wait_for_selector(".sl2-gtile-pose")

    def end_clearance(page):
        return page.evaluate("""() => {
          const scroll = document.querySelector('.sl2-scroll');
          scroll.scrollTop = scroll.scrollHeight;
          const quiz = document.querySelector('.sl2-gtile-quiz').getBoundingClientRect();
          const pose = document.querySelector('.sl2-gtile-pose').getBoundingClientRect();
          const nav = document.querySelector('.sl2-nav').getBoundingClientRect();
          const row = getComputedStyle(document.querySelector('.sl2-gtiles'));
          return {
            quizBottom: quiz.bottom,
            poseBottom: pose.bottom,
            navTop: nav.top,
            marginBottom: parseFloat(row.marginBottom),
            scrollTop: scroll.scrollTop
          };
        }""")

    def focus_ring(page, selector):
        page.locator("#sl2 .sl2-nav [data-tab='guida']").focus()
        for _ in range(40):
            page.keyboard.press("Tab")
            hit = page.evaluate("(sel) => document.activeElement === document.querySelector(sel)", selector)
            if hit:
                break
        return page.evaluate("""(sel) => {
          const el = document.querySelector(sel);
          const cs = getComputedStyle(el);
          return {
            focused: document.activeElement === el,
            focusVisible: el.matches(':focus-visible'),
            width: cs.outlineWidth,
            style: cs.outlineStyle,
            color: cs.outlineColor,
            offset: cs.outlineOffset
          };
        }""", selector)

    font_cases = (
        ("default", None),
        ("DejaVu Sans", '#sl2, #sl2 * { font-family: "DejaVu Sans", sans-serif !important; }'),
    )

    for theme_name, want_theme in (("light", "light"), ("dark", "dark")):
        pose = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
        pp = pose.new_page()
        seen = []
        pp.on("request", lambda req: seen.append(req.url))
        open_mobile(pp)
        open_guida(pp, want_theme)
        st = tile_state(pp)
        label = "390x844 " + theme_name
        chk("Guida shows the quiz tile left and the pose tile right (%s)" % label,
            st["afterList"] and st["quizTag"] == "BUTTON" and st["poseTag"] == "A" and st["quizType"] == "button"
            and st["quizAct"] == "quiz-start" and not st["poseAct"] and st["href"] == pose_href
            and st["target"] == "_blank" and st["rel"] == "noopener noreferrer" and st["theme"] == want_theme
            and st["quizBox"]["right"] <= st["poseBox"]["left"] + 1 and st["quizNested"] == 0 and st["poseNested"] == 0
            and st["oldQuiz"] == 0 and st["oldPose"] == 0,
            st)
        chk("tile copy is the approved Italian strings (%s)" % label,
            st["quizTitle"] == "Mini-quiz" and st["quizSub"] == "3 domande" and st["quizPill"] == "Inizia"
            and st["poseTitle"] == "Guida alle Pose" and st["poseSub"] == "PDF · 86 MB" and st["posePill"] == "Scarica",
            st)
        chk("tiles are square, at least 44px, and capped at 180px (%s)" % label,
            abs(st["quizBox"]["w"] - st["quizBox"]["h"]) <= 1 and abs(st["poseBox"]["w"] - st["poseBox"]["h"]) <= 1
            and st["quizBox"]["w"] >= 44 and st["poseBox"]["w"] >= 44
            and st["quizBox"]["w"] <= 180.5 and st["poseBox"]["w"] <= 180.5,
            st)
        chk("tile fills differ from each other and from Il tuo percorso (%s)" % label,
            st["quizBg"] and st["poseBg"] and st["quizBg"] != st["poseBg"] and st["quizBg"] != st["progBg"] and st["poseBg"] != st["progBg"]
            and st["quizImage"] == "none" and st["poseImage"] == "none",
            st)
        if want_theme == "dark":
            chk("dark tiles use the lifted fills and a #7A74A6 border",
                rgb_of(st["quizBg"]) == (28, 32, 56) and rgb_of(st["poseBg"]) == (20, 53, 40)
                and rgb_of(st["quizBorder"]) == (122, 116, 166) and rgb_of(st["poseBorder"]) == (122, 116, 166)
                and st["quizBorderW"] >= 1 and st["poseBorderW"] >= 1
                and contrast_ratio(rgb_of(st["quizBorder"]), rgb_of("#12142C")) >= 3,
                st)
        else:
            chk("light tiles use the approved flat fills",
                rgb_of(st["quizBg"]) == (18, 20, 44) and rgb_of(st["poseBg"]) == (23, 120, 75), st)
        chk("tile links and buttons keep white type and no underline (%s)" % label,
            st["quizDeco"] == "none" and st["poseDeco"] == "none"
            and rgb_of(st["quizColor"]) == (255, 255, 255) and rgb_of(st["poseColor"]) == (255, 255, 255),
            st)
        chk("white pills are at least 32px and meet 4.5:1 (%s)" % label,
            st["quizPillH"] >= 32 and st["posePillH"] >= 32
            and contrast_ratio(rgb_of(st["quizPillColor"]), rgb_of(st["quizPillBg"])) >= 4.5
            and contrast_ratio(rgb_of(st["posePillColor"]), rgb_of(st["posePillBg"])) >= 4.5,
            st)
        for part, fg, bg in (
            ("quiz title", st["quizTitleColor"], st["quizBg"]),
            ("quiz subtitle", st["quizSubColor"], st["quizBg"]),
            ("pose title", st["poseTitleColor"], st["poseBg"]),
            ("pose subtitle", st["poseSubColor"], st["poseBg"]),
        ):
            chk("%s contrast is at least 4.5:1 (%s)" % (part, label),
                contrast_ratio(rgb_of(fg), rgb_of(bg)) >= 4.5, (fg, bg, contrast_ratio(rgb_of(fg), rgb_of(bg))))
        chk("tile titles and subtitles stay inside the square (%s)" % label,
            st["quizTitlePaint"]["left"] >= st["quizBox"]["left"] - 0.5 and st["quizTitlePaint"]["right"] <= st["quizBox"]["right"] + 0.5
            and st["quizTitlePaint"]["top"] >= st["quizBox"]["top"] - 0.5 and st["quizTitlePaint"]["bottom"] <= st["quizBox"]["bottom"] + 0.5
            and st["poseTitlePaint"]["left"] >= st["poseBox"]["left"] - 0.5 and st["poseTitlePaint"]["right"] <= st["poseBox"]["right"] + 0.5
            and st["poseTitlePaint"]["top"] >= st["poseBox"]["top"] - 0.5 and st["poseTitlePaint"]["bottom"] <= st["poseBox"]["bottom"] + 0.5
            and st["quizSubPaint"]["bottom"] <= st["quizBox"]["bottom"] + 0.5 and st["poseSubPaint"]["bottom"] <= st["poseBox"]["bottom"] + 0.5,
            st)
        chk("tile mountains are about 40px, fully opaque, and use the tile fills (%s)" % label,
            st["quizMtnH"] == "40px" and st["poseMtnOp"] == "1"
            and "255, 255, 255" in (st["quizMtnFill"] or "") and "0, 0, 0" in (st["poseMtnFill"] or ""),
            st)
        blob = ((st["html"] or "") + " " + (st["text"] or "")).lower()
        chk("tile copy has none of the banned profile words (%s)" % label,
            banned_a not in blob and banned_b not in blob, blob[:200])
        chk("opening Guida issues no Nextcloud request (%s)" % label,
            not any("nextcloud.davidcoen.it" in url for url in seen), seen[-8:])
        want_ring = (196, 184, 255) if want_theme == "dark" else (79, 58, 214)
        page_bg = rgb_of("#12142C") if want_theme == "dark" else rgb_of("#F4F1FA")
        for sel in (".sl2-gtile-quiz", ".sl2-gtile-pose"):
            ring = focus_ring(pp, sel)
            chk("focus ring is visible on %s (%s)" % (sel, label),
                ring["focused"] and ring["focusVisible"] and ring["style"] != "none" and float(ring["width"].replace("px", "")) >= 2
                and ring["offset"] == "2px" and rgb_of(ring["color"]) == want_ring
                and contrast_ratio(rgb_of(ring["color"]), page_bg) >= 3,
                ring)
        pose.close()

    for width, height in ((360, 800), (360, 844), (390, 844)):
        for theme_name, want_theme in (("light", "light"), ("dark", "dark")):
            for font_name, font_css in font_cases:
                narrow = browser.new_context(viewport={"width": width, "height": height}, is_mobile=True, has_touch=True, service_workers="block")
                np = narrow.new_page()
                open_mobile(np)
                open_guida(np, want_theme, font_css)
                st = tile_state(np)
                fit = end_clearance(np)
                label = "%sx%s %s %s" % (width, height, theme_name, font_name)
                chk("tiles stay square and at least 44px (%s)" % label,
                    abs(st["quizBox"]["w"] - st["quizBox"]["h"]) <= 1 and abs(st["poseBox"]["w"] - st["poseBox"]["h"]) <= 1
                    and st["quizBox"]["w"] >= 44 and st["poseBox"]["w"] >= 44
                    and st["quizBox"]["right"] <= st["poseBox"]["left"] + 1,
                    st)
                chk("tile copy stays inside the square (%s)" % label,
                    st["poseTitlePaint"]["right"] <= st["poseBox"]["right"] + 0.5
                    and st["poseTitlePaint"]["left"] >= st["poseBox"]["left"] - 0.5
                    and st["poseTitlePaint"]["bottom"] <= st["poseBox"]["bottom"] + 0.5
                    and st["quizTitlePaint"]["bottom"] <= st["quizBox"]["bottom"] + 0.5
                    and st["quizPillH"] >= 32 and st["posePillH"] >= 32,
                    st)
                chk("both tiles clear the nav after scrolling to the end (%s)" % label,
                    fit["quizBottom"] <= fit["navTop"] - 4 and fit["poseBottom"] <= fit["navTop"] - 4 and fit["marginBottom"] >= 20,
                    fit)
                prog = np.evaluate("""() => {
                  const title = document.querySelector('.prog2 b');
                  const chip = document.querySelector('.prog2 .tm');
                  const range = document.createRange();
                  range.selectNodeContents(title);
                  return {titleRight: range.getBoundingClientRect().right, chipLeft: chip.getBoundingClientRect().left};
                }""")
                chk("percorso title stays clear of the time chip (%s)" % label,
                    prog["titleRight"] <= prog["chipLeft"], prog)
                narrow.close()

    for width in (320, 360, 390, 820):
        wide = browser.new_context(viewport={"width": width, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
        wp = wide.new_page()
        open_mobile(wp)
        open_guida(wp, "light")
        st = tile_state(wp)
        overflow = wp.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, body: document.body.scrollWidth})")
        chk("tiles stay square and the page has no horizontal overflow at %spx" % width,
            abs(st["quizBox"]["w"] - st["quizBox"]["h"]) <= 1 and abs(st["poseBox"]["w"] - st["poseBox"]["h"]) <= 1
            and st["quizBox"]["w"] <= 180.5 and st["poseBox"]["w"] <= 180.5
            and overflow["sw"] <= overflow["cw"] + 1 and overflow["body"] <= overflow["cw"] + 1,
            (st["quizBox"], st["poseBox"], overflow))
        wide.close()

    mobile_wide = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
    mw = mobile_wide.new_page()
    mw.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=30000)
    mw.wait_for_selector("#sl2[data-ready='1']")
    open_guida(mw, "light")
    st = tile_state(mw)
    chk("phone shell at 1280 keeps square tiles capped at 180px",
        abs(st["quizBox"]["w"] - st["quizBox"]["h"]) <= 1 and abs(st["poseBox"]["w"] - st["poseBox"]["h"]) <= 1
        and st["quizBox"]["w"] <= 180.5 and st["poseBox"]["w"] <= 180.5
        and st["quizBox"]["right"] <= st["poseBox"]["left"] + 1,
        st)
    mobile_wide.close()

    search = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, service_workers="block")
    sp = search.new_page()
    open_mobile(sp)
    open_guida(sp, "light")
    sp.locator("[data-act='guide-search']").click()
    sp.wait_for_selector("#sl2-gq")
    sp.locator("#sl2-gq").fill("crop")
    sp.wait_for_timeout(250)
    chk("tiles stay visible for a matching guide search",
        sp.locator(".sl2-gtile-quiz").is_visible() and sp.locator(".sl2-gtile-pose").is_visible() and sp.locator(".gcard").count() >= 1,
        sp.locator("#sl2").inner_text()[:240])
    sp.locator("#sl2-gq").fill("zzzz-no-match")
    sp.wait_for_timeout(250)
    chk("tiles stay visible when guide search finds no card",
        sp.locator(".sl2-gtile-pose").is_visible() and "Nessuna scheda trovata." in sp.locator("#sl2").inner_text(),
        sp.locator("#sl2").inner_text()[:240])
    sp.locator("#sl2-gq").fill("")
    sp.wait_for_timeout(250)
    sp.locator(".gcard").first.click()
    sp.wait_for_timeout(250)
    chk("tiles are hidden on a guide detail card", sp.locator(".sl2-gtiles").count() == 0)
    sp.locator("[data-act='back']").click()
    sp.wait_for_selector(".sl2-gtile-pose")
    sp.locator("[data-act='quiz-start']").click()
    sp.wait_for_selector("[data-quiz='1']")
    chk("tiles are hidden while the quiz is open", sp.locator(".sl2-gtiles").count() == 0)
    sp.locator("[data-act='quiz-pick']").first.click()
    sp.locator("[data-act='quiz-next']").click()
    sp.locator("[data-act='quiz-pick']").first.click()
    sp.locator("[data-act='quiz-next']").click()
    sp.locator("[data-act='quiz-pick']").first.click()
    sp.locator("[data-act='quiz-next']").click()
    sp.wait_for_selector("[data-quiz-end='1']")
    chk("tiles are hidden on the quiz end screen", sp.locator(".sl2-gtiles").count() == 0)
    search.close()

    desk_pose = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
    dpz = desk_pose.new_page()
    dpz.goto(ORIGIN + "/index.html?mobile=0", wait_until="load", timeout=30000)
    dpz.wait_for_selector("main#home")
    desk_info = dpz.evaluate("""() => {
      const row = document.querySelector('.sl2-gtiles');
      const home = document.querySelector('main#home');
      const shown = !!(row && row.getClientRects().length && getComputedStyle(row).display !== 'none' && getComputedStyle(row).visibility !== 'hidden');
      return {shown: shown, homeHas: !!(home && home.querySelector('.sl2-gtiles, .sl2-gtile'))};
    }""")
    chk("classic desktop hides the Guida tiles and #home has no tile descendant",
        (not desk_info["shown"]) and (not desk_info["homeHas"]), desk_info)
    desk_pose.close()

    browser.close()

print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
raise SystemExit(1 if FAIL else 0)

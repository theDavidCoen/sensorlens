#!/usr/bin/env python3
"""2.2.0 phone UI at 390x844, plus a desktop regression of the classic page.

The shared suite URL ends with ?mobile=0 so older tests stay on the classic UI.
This file derives the origin from that URL and opts in with ?mobile=1.
"""
import json
import os
import re
import tempfile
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
    page.wait_for_selector("#sl2-result")
    chk("35mm GM has no OpticalLimits card", page.locator("[data-ol-card]").count() == 0, page.locator("#sl2-result").inner_text()[:200])

    back_home(page)
    page.locator("#sl2-q").fill("85mm f/1.4 GM II")
    page.wait_for_selector("[data-act='pick-lens']")
    page.locator("[data-act='pick-lens']", has_text="GM II").first.click()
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
    page.wait_for_timeout(200)
    owned_text = page.locator("#sl2").inner_text()
    chk("L'ho comprata moves the lens to Possiedo", "Viltrox AF 16mm" in owned_text and page.locator("[data-view='owned']").inner_text().startswith("Possiedo"))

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
    chk("guida has five cards and the quiz", page.locator("[data-guide]").count() >= 5 and "Metti alla prova" in page.locator("#sl2").inner_text())
    shot(page, "sl2-10-guida")
    page.locator("[data-guide='crop']").click()
    page.wait_for_selector(".sl2-diagram, .sl2-main svg")
    chk("opened card is diagram first and offers the calculator", "Provalo nel calcolatore" in page.locator("#sl2").inner_text() and page.locator("#sl2 svg").count() > 0)
    page.locator("[data-act='guide-try']").click()
    page.wait_for_selector("#sl2-result, #sl2-cam")
    page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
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
    sp.wait_for_selector("[data-ol-card='1']")
    shot(sp, "sl2-12-risultato-resume")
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
    chk("scheda guida: diagram, numbered points and a real number from the kit", "Provalo nel calcolatore" in ap.locator("#sl2").text_content() and ap.locator("#sl2 .pts").count() >= 1)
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
        safe: navRule.indexOf('safe-area-inset-bottom') >= 0,
        pinned: navRule.indexOf('bottom') >= 0
      };
    }""")
    chk("tab bar is a sibling at the bottom of the dvh shell",
        nav["shell"] == "fixed" and nav["transform"] == "none" and nav["dvh"] is True
        and nav["inScroll"] is False and nav["scrollers"] == 1 and nav["safe"] is True and nav["pinned"] is True
        and nav["bottom"] == "0px" and nav["gap"] <= 1 and nav["h"] >= 70 and "Corredo" in nav["label"], nav)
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
    chk("play store url stays a placeholder", "id=PLACEHOLDER" in page_src and "play.google.com/store/apps/details?id=PLACEHOLDER" in page_src)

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
    mp.wait_for_selector("#sl2-result[data-fit='0']")
    mismatch = mp.locator("#sl2-result").inner_text()
    chk("a Fuji lens on the A6700 shows Attacco diverso and no equivalents", "Attacco diverso" in mismatch and "Compatibile" not in mismatch and "focale equivalente" not in mismatch and "sfocato equivalente" not in mismatch, mismatch[:240])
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
    chk("step 2 refuses a body on another mount", sp2.locator("[data-act='scelta-pick'][data-id='sony-a6700']").count() == 0 and "Attacco diverso" in sp2.locator("#sl2").inner_text())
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
    sv.wait_for_selector("#sl2-result")
    chk("a poisoned saved focal does not offer Azzera corredo", sv.locator("[data-render-error]").count() == 0 and "Qualcosa non torna" not in sv.locator("#sl2").inner_text())
    sv.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    sv.locator("[data-act='saved-open']").click()
    sv.wait_for_selector("[data-saved='c-ok1234']")
    saved_txt = sv.locator("[data-saved='1']").inner_text()
    chk("a bad second focal falls back to the first", "35 mm" in saved_txt and "50 mm" in saved_txt and "NaN" not in saved_txt and "<img" not in sv.locator("[data-saved='1']").inner_html(), saved_txt[:240])
    chk("a saved id outside the pattern is dropped", sv.locator(".sl2-row[data-saved]").count() == 3)
    sv.locator("[data-act='saved-open-one'][data-id='c-ok1234']").click()
    sv.wait_for_selector("#sl2-result")
    opened = sv.locator("#sl2").inner_text()
    chk("opening a saved calc with a bad second focal shows no NaN", "NaN" not in opened and "Azzera corredo" not in opened, opened[:240])
    sv.evaluate("() => { SL2.formatF = function () { return '<img src=x onerror=window.__sl2xss=1>'; }; }")
    sv.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    sv.locator("[data-act='saved-open']").click()
    sv.wait_for_selector("[data-saved='c-titlexss']")
    title_html = sv.locator("[data-saved='c-titlexss'] b").inner_html()
    chk("the saved calculation title is escaped", "&lt;img" in title_html and sv.locator("[data-saved='c-titlexss'] img").count() == 0 and sv.evaluate("() => window.__sl2xss || 0") == 0, title_html[:180])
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
    bp.wait_for_selector("#sl2-result")
    bp.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    bp.wait_for_selector("#sl2-q")
    chk("the active Calcola tab returns to step 1", bp.locator("#sl2-result").count() == 0)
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
    link_info = ap.evaluate("""() => [...document.querySelectorAll('[data-about] a')].map(a => ({href: a.getAttribute('href'), rel: a.getAttribute('rel'), target: a.getAttribute('target')}))""")
    chk("about links use rel=noopener",
        link_info[0]["href"] == "https://github.com/theDavidCoen/sensorlens"
        and link_info[0]["href"].startswith("https://") and "noopener" in (link_info[0]["rel"] or "") and link_info[0]["target"] == "_blank"
        and link_info[1]["href"] == "privacy-cookie.html" and "noopener" in (link_info[1]["rel"] or "") and link_info[1]["target"] == "_blank",
        link_info)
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
        and "Cerca su RCE" in card_text and "L'ho comprata" in card_text, card_text[:240])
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
    ag.locator("[data-act='mark']").click()
    ag.wait_for_selector("[data-toast='1']")
    mark = ag.locator("[data-act='mark']")
    filled = ag.evaluate("""() => {
      const svg = document.querySelector("[data-act='mark'] svg");
      return svg ? getComputedStyle(svg).fill : '';
    }""")
    chk("the guide bookmark saves the card",
        ag.locator("[data-toast='1']").inner_text() == "Scheda salvata"
        and mark.get_attribute("aria-pressed") == "true"
        and filled not in ("none", ""), filled)
    guide_id = ag.locator("[data-guide-open]").get_attribute("data-guide-open")
    ag.locator("[data-act='back']").first.click()
    ag.wait_for_selector("[data-saved-guides='1']")
    chk("saved guide cards are listed at the top of Guida",
        guide_id and ag.locator("[data-saved-guide='%s']" % guide_id).count() == 1)
    ag.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    ag.locator("[data-sheet='backup']").click()
    ag.wait_for_selector("#sl2-backup")
    guide_backup = json.loads(ag.locator("#sl2-backup").input_value())
    chk("the backup includes saved guide cards", guide_backup.get("savedGuides") == [guide_id], guide_backup.get("savedGuides"))
    ag.evaluate("""() => {
      const extra = JSON.parse(localStorage.getItem('sensorlens.v2.extra') || '{}');
      extra.marks = [];
      localStorage.setItem('sensorlens.v2.extra', JSON.stringify(extra));
    }""")
    ag.locator("#sl2-kit-file").set_input_files({
        "name": "guides-roundtrip.json", "mimeType": "application/json",
        "buffer": json.dumps(guide_backup).encode(),
    })
    ag.wait_for_timeout(400)
    restored = json.loads(ag.evaluate("() => localStorage.getItem('sensorlens.v2.extra')"))
    chk("saved guide cards survive a backup round trip", restored.get("marks") == [guide_id], restored.get("marks"))
    ag.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    ag.locator("[data-saved-guide='%s']" % guide_id).click()
    ag.wait_for_selector("[data-act='mark'][aria-pressed='true']")
    ag.locator("[data-act='mark']").click()
    ag.wait_for_function("() => { const t = document.querySelector('[data-toast]'); return t && t.textContent === 'Rimossa dai salvati'; }")
    chk("the guide bookmark removes a saved card", ag.locator("[data-act='mark']").get_attribute("aria-pressed") == "false")
    ag.locator("[data-act='guide-lens']").click()
    ag.wait_for_selector("#sl2-result, #sl2-cam")
    chk("the kit pill opens the calculator", ag.locator("#sl2-result, #sl2-cam").count() >= 1)
    ag.locator("#sl2 .sl2-nav [data-tab='guida']").click()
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
    stub_share(sh, "share")
    sh.locator("[data-act='quiz-share']").click()
    sh.wait_for_function("() => window.__shareLog && window.__shareLog.length === 1")
    shared = sh.evaluate("() => window.__shareLog[0]")
    chk("quiz share uses navigator.share with the score and the app url",
        shared.get("text", "").startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.") and "https://www.sensorlens.it/" in shared.get("text", ""), shared)
    stub_share(sh, "abort")
    sh.locator("[data-act='quiz-share']").click()
    sh.wait_for_timeout(350)
    chk("cancelling share stays quiet", sh.locator("[data-toast='1']").count() == 0 and sh.locator("[data-share-fallback='1']").count() == 0)
    stub_share(sh, "share-fail")
    sh.locator("[data-act='quiz-share']").click()
    sh.wait_for_selector("[data-toast='1']")
    chk("a rejected share falls back to the clipboard",
        sh.locator("[data-toast='1']").inner_text() == "Copiato negli appunti"
        and sh.evaluate("() => window.__copyLog[0] || ''").startswith("SensorLens mini-quiz: 3 su 3. Occhio fino."))
    stub_share(sh, "clipboard")
    sh.locator("[data-act='quiz-share']").click()
    sh.wait_for_function("() => window.__copyLog && window.__copyLog.length === 1")
    chk("quiz share copies when the share sheet is missing",
        sh.evaluate("() => window.__copyLog[0]").startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.")
        and sh.locator("[data-toast='1']").inner_text() == "Copiato negli appunti")
    stub_share(sh, "exec")
    sh.evaluate("() => { window.__focusLog = []; const btn = document.querySelector('[data-act=quiz-share]'); if (btn) btn.focus(); }")
    sh.locator("[data-act='quiz-share']").click()
    sh.wait_for_function("() => window.__execLog && window.__execLog.length === 1")
    copied = sh.evaluate("() => window.__execLog[0]")
    focus_log = sh.evaluate("() => window.__focusLog || []")
    saw_area = False
    restored_focus = False
    for item in focus_log:
        if item.get("tag") == "TEXTAREA":
            saw_area = True
        elif saw_area and item.get("act") == "quiz-share":
            restored_focus = True
            break
    chk("quiz share uses a hidden field when the clipboard is missing",
        copied.get("cmd") == "copy" and copied.get("value", "").startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.")
        and sh.locator("[data-toast='1']").inner_text() == "Copiato negli appunti", copied)
    chk("the hidden copy field gives focus back", saw_area and restored_focus, focus_log)
    stub_share(sh, "fail")
    sh.locator("[data-act='quiz-share']").click()
    sh.wait_for_selector("[data-share-fallback='1']")
    fallback = sh.locator("[data-share-fallback='1']").input_value()
    chk("quiz share shows the text when every copy path fails",
        fallback.startswith("SensorLens mini-quiz: 3 su 3. Occhio fino.") and "https://www.sensorlens.it/" in fallback, fallback[:180])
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
        result_copy.startswith("Calcolo SensorLens:") and "https://www.sensorlens.it/" in result_copy
        and cal.locator("[data-toast='1']").inner_text() == "Copiato negli appunti", result_copy[:180])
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
        pin_bar(bp, "Risultato")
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
    fp.locator(".sl2-sheet [data-act='b-format'][data-fmt='apsc']").click()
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

    def try_card(gid):
        open_guide(gid)
        btn = fp.locator("[data-act='guide-try']")
        spec = {
            "f": btn.get_attribute("data-f"),
            "a": btn.get_attribute("data-a"),
            "back": btn.get_attribute("data-back"),
        }
        btn.click()
        fp.wait_for_selector("#sl2-result")
        text = fp.locator("#sl2").inner_text()
        fp.locator("[data-act='back']").first.click()
        fp.wait_for_selector("[data-guide-open='%s']" % gid)
        return spec, text

    samples = {}
    for gid in ("crop", "blur", "formats", "ol", "mounts"):
        samples[gid] = try_card(gid)
    crop_spec, crop_result = samples["crop"]
    blur_spec, blur_result = samples["blur"]
    fmt_spec, fmt_result = samples["formats"]
    ol_spec, ol_result = samples["ol"]
    mount_spec, mount_result = samples["mounts"]
    chk("Provalo nel calcolatore prefills each guide card and returns to it",
        crop_spec["f"] == "50" and crop_spec["a"] == "1.8" and "50" in crop_result and "1,8" in crop_result and "A1" in crop_result
        and blur_spec["a"] == "1.8" and "1,8" in blur_result
        and fmt_spec["a"] == "2.8" and "2,8" in fmt_result
        and mount_spec["f"] == "35" and mount_spec["a"] == "1.4" and "35" in mount_result and "1,4" in mount_result
        and ol_spec["f"] and ol_spec["back"] == "ol" and str(round(float(ol_spec["f"]))) in ol_result
        and crop_spec["back"] == "crop",
        {"crop": crop_spec, "ol": ol_spec, "mount": mount_spec})

    fp.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    fp.locator("[data-act='catalog'][data-cat='bodies']").click()
    fp.locator("#sl2-find").fill("A7 IV")
    fp.wait_for_selector("[data-body-card='sony-a7-iv']")
    fp.locator("[data-body-card='sony-a7-iv'] [data-act='body-use']").click()
    fp.wait_for_function("() => { const t = document.querySelector('.bodytag'); return t && t.textContent.indexOf('A7 IV') >= 0; }")
    chk("a body card can become the current camera", "A7 IV" in fp.locator(".bodytag").inner_text())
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
    chk("the backup includes price targets, saved calculations and the streak",
        exported.get("targets", {}).get(wish_u) == 350
        and exported.get("calcs", [{}])[0].get("id") == "c-ab12"
        and exported.get("streak") == {"last": "2026-12-03", "n": 4}
        and exported.get("savedGuides") == ["crop"],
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
    chk("a backup imported into cleared storage restores targets, calcs and the streak",
        restored.get("targets") == {wish_u: 350}
        and [c.get("id") for c in restored.get("calcs", [])] == ["c-ab12"]
        and restored.get("streak") == {"last": "2026-12-03", "n": 4}
        and restored.get("marks") == ["crop"]
        and fr.locator(".tgin, [data-target], [data-price-target]").count() == 0,
        restored)
    fr.locator("#sl2 .sl2-nav [data-tab='guida']").click()
    fr.wait_for_selector("[data-saved-guides='1']")
    chk("duplicate saved guide ids are stored once", fr.locator("[data-saved-guide='crop']").count() == 1)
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
        and kept.get("marks") == ["crop"]
        and [c.get("id") for c in kept.get("calcs", [])] == ["c-ab12"]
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

    def storage_dump(pg):
        return pg.evaluate("""async () => {
          const ls = {};
          for (let i = 0; i < localStorage.length; i++) {
            const k = localStorage.key(i);
            ls[k] = localStorage.getItem(k);
          }
          return {ls: ls, ss: sessionStorage.length};
        }""")

    plain = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1)
    ip = plain.new_page()
    open_mobile(ip)
    ip.wait_for_timeout(200)
    after = storage_dump(ip)
    chk("without debug=insets the readout is absent", ip.locator("#sl2-insets").count() == 0)
    plain.close()

    flagged = browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=1)
    fp = flagged.new_page()
    open_mobile(fp, "mobile=1&debug=insets")
    fp.wait_for_selector("#sl2-insets")
    outside = fp.evaluate("""() => {
      const box = document.getElementById('sl2-insets');
      const root = document.getElementById('sl2');
      return !!(box && root && !root.contains(box));
    }""")
    text = fp.locator("#sl2-insets-text").inner_text()
    sw_name = re.search(r'const VERSION = "([^"]+)"', open(os.path.join(REPO, "site", "sw.js"), encoding="utf-8").read()).group(1)
    chk("debug=insets readout sits outside the shell and reports the screen",
        outside and "innerHeight" in text and "safe-area-inset-bottom" in text and "APP_VERSION" in text and sw_name in text and "build " in text, text[:400])
    after_f = storage_dump(fp)
    def own_keys(dump):
        return [k for k in dump["ls"] if "inset" in k.lower() or k.startswith("sensorlens.debug")]
    chk("debug=insets writes nothing to storage", after["ss"] == 0 and after_f["ss"] == 0 and not own_keys(after) and not own_keys(after_f), (after, after_f))
    flagged.close()

    browser.close()

print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
raise SystemExit(1 if FAIL else 0)

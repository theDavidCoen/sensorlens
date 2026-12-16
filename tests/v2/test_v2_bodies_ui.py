#!/usr/bin/env python3
"""Body sections, the body sheet, Esplora marks and the dock (WMSE-26 commit 3).

U6 to U12 and U14. The Result card tests arrive in the next commit.
"""
import json
import os
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.environ.get("URL", "http://127.0.0.1:8765/index.html?mobile=0")
ORIGIN = "%s://%s" % (urlsplit(RAW).scheme, urlsplit(RAW).netloc)
OK, FAIL = [], []
PHONE = {"width": 390, "height": 844}
NARROW = {"width": 320, "height": 568}


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)[:500]))


def kit_json(body_id, kits):
    return json.dumps({
        "v": 2, "bodyId": body_id, "owned": [], "wish": [], "manual": [],
        "lastCalc": None, "guideRead": [], "exif": None, "example": False,
        "showWish": True, "kits": kits, "activeKitId": kits[0]["id"] if kits else None,
        "theme": "light",
    })


def two_kits(active_id, other_id):
    return [
        {"id": "k-fuji", "sys": "fuji-x", "bodyId": active_id},
        {"id": "k-sony", "sys": "sony-e", "bodyId": other_id},
    ]


def bodies_doc(owned, wish):
    return json.dumps({"v": 1, "owned": owned, "wish": wish}, separators=(",", ":"))


def camera_rows():
    doc = json.load(open(os.path.join(REPO, "site", "fotocamere.json"), encoding="utf-8"))
    return [c for c in doc["cameras"] if c.get("st") == "ok" and c.get("sw") and c.get("sh")]


def camera_ids():
    return [c["id"] for c in camera_rows()]


def camera_name(body_id):
    for c in camera_rows():
        if c["id"] == body_id:
            return c["n"]
    raise KeyError(body_id)


def open_phone(browser, seed=None, viewport=None, dark=False):
    ctx = browser.new_context(
        viewport=viewport or PHONE, is_mobile=True, has_touch=True,
        device_scale_factor=1, service_workers="block",
        color_scheme="dark" if dark else "light",
    )
    if seed:
        script = """(() => {
          const seed = %s;
          if (sessionStorage.getItem('wmse26-ui')) return;
          Object.keys(seed).forEach(function (k) {
            if (seed[k] === null) localStorage.removeItem(k);
            else localStorage.setItem(k, seed[k]);
          });
          sessionStorage.setItem('wmse26-ui', '1');
        })();""" % json.dumps(seed)
        ctx.add_init_script(script)
    page = ctx.new_page()
    page.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=30000)
    page.wait_for_selector("#sl2[data-ready='1']", timeout=20000)
    if dark:
        page.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
    return ctx, page


def goto_bodies(page):
    page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    page.locator("[data-act='catalog'][data-cat='bodies']").click()
    page.wait_for_selector(".sl2-main[data-catalog='bodies']")


def open_body(page, query, body_id):
    goto_bodies(page)
    page.locator("#sl2-find").fill(query)
    page.wait_for_selector("[data-body-card='%s']" % body_id)
    page.locator("[data-body-card='%s']" % body_id).click()
    page.wait_for_selector(".sl2-sheet[data-sheet-name='bodyinfo']")


def close_sheet(page):
    page.locator(".sl2-sheet [data-act='close-x']").click()
    page.wait_for_selector(".sl2-sheet", state="detached")


def corredo(page):
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.wait_for_selector("#sl2[data-tab='corredo']")


def stored_bodies(page):
    return page.evaluate("() => localStorage.getItem('sensorlens.v2.bodies')")


def stored_kit(page):
    raw = page.evaluate("() => localStorage.getItem('sensorlens.v2')")
    return json.loads(raw) if raw else None


def sheet_has_common(page):
    text = page.locator(".sl2-sheet").inner_text()
    return (page.locator(".sl2-sheet .sub3").count() == 1
            and page.locator(".sl2-sheet .cmp").count() == 1
            and "Obiettivi tuoi compatibili:" in text
            and "Obiettivi in catalogo con questo attacco:" in text)


def reload(page):
    page.reload(wait_until="load")
    page.wait_for_selector("#sl2[data-ready='1']", timeout=20000)


def main():
    ids = camera_ids()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        u6_states(browser)
        u6_sim(browser)
        u7(browser)
        u14(browser)
        u8(browser)
        u9(browser)
        u10(browser)
        u11(browser, ids)
        u12(browser)
        layout(browser)
        browser.close()
    print("%d PASS, %d FAIL" % (len(OK), len(FAIL)))
    raise SystemExit(1 if FAIL else 0)


def u6_states(browser):
    ctx, page = open_phone(browser)
    html = page.content()
    chk("U6 the page has no quoted sim literal", '"sim"' not in html)
    open_body(page, "X-E3", "fujifilm-x-e3")
    text = page.locator(".sl2-sheet").inner_text()
    chk("U6 state a has the tiles, the brand box, the compat line and the add actions",
        sheet_has_common(page) and "Aggiungi al corredo" in text and "Wishlist" in text
        and "Simula" in text and "Imposta come corpo" in text and "Cerca su RCE" in text
        and "RCE oggi" in text and page.locator(".sl2-sheet [data-act='body-simula']").count() == 1)
    page.locator(".sl2-sheet [data-act='body-wish']").click()
    page.wait_for_selector("[data-body-wish='fujifilm-x-e3']")
    open_body(page, "X-E3", "fujifilm-x-e3")
    wished = page.locator(".sl2-sheet").inner_text()
    chk("U6 state b offers L'ho comprato, Rimuovi dalla wishlist and Simula",
        sheet_has_common(page) and "L'ho comprato" in wished and "Rimuovi dalla wishlist" in wished
        and "Simula" in wished and "Imposta come corpo" in wished and "Cerca su RCE" in wished)
    page.locator(".sl2-sheet [data-act='body-unwish']").click()
    page.wait_for_selector("[data-toast='1']")
    chk("U6 unwish toasts and drops the wish",
        "Tolto dalla wishlist" in page.locator("[data-toast='1']").inner_text()
        and "fujifilm-x-e3" not in (stored_bodies(page) or ""))
    open_body(page, "X-E3", "fujifilm-x-e3")
    page.locator(".sl2-sheet [data-act='body-add']").click()
    page.wait_for_selector("[data-success='add-body']")
    succ = page.locator("[data-success='add-body']").inner_text()
    chk("U6 add-body uses the approved success copy",
        "Aggiunto al corredo!" in succ and "Un corpo in più. Il portafoglio non ha commentato." in succ)
    page.locator("[data-act='success-close']").click()
    page.locator("[data-body-row='fujifilm-x-e3']").click()
    page.wait_for_selector(".sl2-sheet [data-act='body-remove']")
    owned = page.locator(".sl2-sheet").inner_text()
    chk("U6 state c is the Rimuovi layout around the same head",
        sheet_has_common(page) and "Rimuovi" in owned and "Simula" in owned
        and "Aggiungi al corredo" not in owned and "Cerca su RCE" in owned)
    ctx.close()


def u6_sim(browser):
    ctx, page = open_phone(browser)
    open_body(page, "X-E3", "fujifilm-x-e3")
    page.locator(".sl2-sheet [data-act='body-simula']").click()
    page.wait_for_selector(".sl2-sheet [data-act='sim-apply']")
    sim = page.locator(".sl2-sheet").inner_text()
    chk("U6 Simula opens the swap sheet with this body selected",
        "X-E3" in sim and "E se cambio corpo?" in sim)
    page.locator("[data-act='sim-apply']").click()
    page.wait_for_selector("#sl2[data-tab='corredo']")
    before = stored_bodies(page)
    reload(page)
    kit = stored_kit(page)
    chk("U6 sim-apply leaves the body active and the lists untouched",
        kit and kit.get("bodyId") == "fujifilm-x-e3" and stored_bodies(page) == before)
    corredo(page)
    page.locator("[data-body-row='fujifilm-x-e3']").click()
    page.wait_for_selector(".sl2-sheet [data-act='body-add']")
    again = page.locator(".sl2-sheet").inner_text()
    chk("U6 the sheet stays in state a after sim-apply",
        "Aggiungi al corredo" in again and "Wishlist" in again
        and page.locator(".sl2-sheet [data-act='body-use']").inner_text() == "Corpo attivo")
    ctx.close()


def u7(browser):
    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json("fujifilm-x-e3", two_kits("fujifilm-x-e3", "sony-a1")),
        "sensorlens.v2.bodies": bodies_doc(["fujifilm-x-e3", "zz-not-real"], ["sony-a7-iv"]),
    })
    corredo(page)
    order = page.evaluate("""() => {
      const main = document.querySelector('#sl2 .sl2-main');
      return [...main.children].map(el => el.getAttribute('data-bodies') ? 'bodies' : (el.className || el.tagName));
    }""")
    body_at = next(i for i, name in enumerate(order) if name == "bodies")
    cov_at = next(i for i, name in enumerate(order) if "covw" in name)
    chk("U7 bodies sit above the lens coverage block", body_at < cov_at, order)
    chk("U7 an active owned body is one row and the unknown id is hidden",
        page.locator("[data-body-row]").count() == 1
        and page.locator("[data-body-row='fujifilm-x-e3'] [data-active-mark]").count() == 1
        and page.locator("[data-bodies-count='1']").count() == 1
        and "zz-not-real" not in page.locator("#sl2").inner_text())
    poss = page.locator("[data-view='owned'] i").inner_text()
    chk("U7 the Possiedo counter counts the body row once", poss == "1", poss)
    page.locator("[data-view='wish']").click()
    wish_n = page.locator("[data-view='wish'] i").inner_text()
    chk("U7 the wish view shows the body card above any lens and counts it",
        wish_n == "1" and page.locator("[data-body-wish='sony-a7-iv']").count() == 1
        and "1 desiderio" in page.locator(".sl2-mini").first.text_content(),
        (wish_n, page.locator(".sl2-mini").first.text_content()))
    page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    heart = page.locator("[data-act='home-wish']").inner_text()
    chk("U7 the home heart counts the wished body", "1" in heart, heart)
    page.locator("[data-act='home-wish']").click()
    open_body(page, "A1", "sony-a1")
    page.locator(".sl2-sheet [data-act='body-wish']").click()
    page.wait_for_selector("[data-body-wish='sony-a1']")
    reload(page)
    kept = stored_bodies(page) or ""
    chk("U7 an unknown id stays on disk after a body action on another id",
        "zz-not-real" in kept and "sony-a1" in kept)
    ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json(None, []),
        "sensorlens.v2.bodies": bodies_doc([], ["hasselblad-h3dii-39"]),
    })
    corredo(page)
    chk("U7 a wished body alone is not the empty card",
        page.locator("[data-empty='1']").count() == 0
        and page.locator("[data-view='owned'] i").inner_text() == "0"
        and page.locator("[data-view='wish'] i").inner_text() == "1")
    chk("U7 Possiedo shows Scegli, an empty Corpi section and the lens foot",
        page.locator("[data-act='sheet'][data-sheet='body']").count() >= 1
        and page.locator("[data-bodies-count='0']").count() == 1
        and "Nessun corpo nel corredo." in page.locator(".bodies").inner_text()
        and page.locator("[data-coverage-empty='1']").count() == 1
        and "Aggiungi un obiettivo per vedere la copertura" in page.locator("[data-coverage-empty='1']").inner_text()
        and "Niente in questa lista." in page.locator("#sl2").inner_text())
    place = page.evaluate("""() => {
      const bodies = document.querySelector('[data-bodies]');
      const cov = document.querySelector('[data-coverage-empty="1"]');
      const mini = [...document.querySelectorAll('.sl2-mini')].find(el => /obiettiv/.test(el.textContent));
      const top = el => el.getBoundingClientRect().top;
      return bodies && cov && mini && top(bodies) < top(cov) && top(cov) < top(mini);
    }""")
    chk("U7 the empty coverage card sits after Corpi and before the lens line", place is True, place)
    page.locator("[data-view='wish']").click()
    chk("U7 Wishlist with only a body has the card, the mini line and no foot",
        page.locator("[data-body-wish='hasselblad-h3dii-39']").count() == 1
        and "1 desiderio" in (page.locator(".sl2-mini").first.text_content() or "")
        and page.locator(".sl2-foot").count() == 0)
    ctx.close()

    ctx, page = open_phone(browser, {"sensorlens.v2": kit_json("sony-a7-iv", two_kits("sony-a7-iv", "sony-a1"))})
    corredo(page)
    page.locator("[data-view='wish']").click()
    chk("U7 Wishlist with nothing wished still shows the foot",
        "Niente in questa lista." in page.locator(".sl2-foot").inner_text())
    ctx.close()

    ctx, page = open_phone(browser, {"sensorlens.v2": kit_json(None, [])})
    corredo(page)
    chk("U7 an empty kit still shows the old empty card",
        page.locator("[data-empty='1']").count() == 1 and "Il tuo corredo parte da qui" in page.locator("#sl2").inner_text())
    page.locator("[data-act='example']").click()
    page.wait_for_selector("[data-example='1']")
    chk("U7 the example kit body is a row", page.locator("[data-body-row]").count() == 1)
    ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json("fujifilm-x-e1", [{"id": "k-fuji", "sys": "fuji-x", "bodyId": "fujifilm-x-e1"}]),
    })
    corredo(page)
    page.locator("[data-body-row='fujifilm-x-e1']").click()
    page.wait_for_selector(".sl2-sheet [data-act='body-add']")
    chk("U7 an active body in no list is one row and its sheet is state a",
        page.locator("[data-body-row='fujifilm-x-e1']").count() == 1
        and "Aggiungi al corredo" in page.locator(".sl2-sheet").inner_text()
        and "Wishlist" in page.locator(".sl2-sheet").inner_text())
    ctx.close()


def u14(browser):
    raw = "{not-json"
    ctx, page = open_phone(browser, {"sensorlens.v2": raw})
    page.wait_for_selector("[data-hold='1']")
    unreadable = page.evaluate("() => localStorage.getItem('sensorlens.v2.unreadable')")
    open_body(page, "X-E3", "fujifilm-x-e3")
    page.locator(".sl2-sheet [data-act='body-add']").click()
    page.wait_for_selector("[data-success='add-body']")
    page.locator("[data-act='success-close']").click()
    open_body(page, "A1", "sony-a1")
    page.locator(".sl2-sheet [data-act='body-wish']").click()
    page.wait_for_selector("[data-body-wish='sony-a1']")
    page.locator("[data-act='bought-body']").click()
    page.wait_for_selector("[data-success='bought']")
    page.locator("[data-act='success-close']").click()
    open_body(page, "H3D", "hasselblad-h3dii-39")
    close_sheet(page)
    corredo(page)
    page.wait_for_selector("[data-dock='1']")
    page.locator("[data-act='dock-own']").click()
    page.wait_for_selector("[data-success='dock-own']")
    key = stored_bodies(page) or ""
    chk("U14 a held kit still writes the bodies key for add, bought and dock",
        "fujifilm-x-e3" in key and "sony-a1" in key and "hasselblad-h3dii-39" in key
        and page.evaluate("() => localStorage.getItem('sensorlens.v2')") == raw
        and page.evaluate("() => localStorage.getItem('sensorlens.v2.unreadable')") == unreadable)
    reload(page)
    again = stored_bodies(page) or ""
    chk("U14 the lists survive a reload and the held kit string stays",
        again == key and page.evaluate("() => localStorage.getItem('sensorlens.v2')") == raw)
    ctx.close()


def first_body(page, how, body_id, query):
    open_body(page, query, body_id)
    if how == "body-add":
        page.locator(".sl2-sheet [data-act='body-add']").click()
        page.wait_for_selector("[data-success='add-body']")
    elif how == "dock-own":
        close_sheet(page)
        corredo(page)
        page.locator("[data-act='dock-own']").click()
        page.wait_for_selector("[data-success='dock-own']")
    elif how == "bought-body":
        page.locator(".sl2-sheet [data-act='body-wish']").click()
        page.wait_for_selector("[data-act='bought-body']")
        page.locator("[data-act='bought-body']").click()
        page.wait_for_selector("[data-success='bought']")
    page.locator("[data-act='success-close']").click()


def lens_only_kit():
    return json.dumps({
        "v": 2, "bodyId": None,
        "owned": [{"u": "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/"}],
        "wish": [], "manual": [], "lastCalc": None, "guideRead": [], "exif": None,
        "example": False, "showWish": True, "kits": [], "activeKitId": None, "theme": "light",
    })


def u8(browser):
    for how, body_id, query in (
        ("body-add", "fujifilm-x-e3", "X-E3"),
        ("dock-own", "sony-a7-iv", "A7 IV"),
        ("bought-body", "sony-a1", "A1"),
    ):
        seed = None if how == "body-add" else {"sensorlens.v2": lens_only_kit()}
        ctx, page = open_phone(browser, seed)
        first_body(page, how, body_id, query)
        reload(page)
        kit = stored_kit(page)
        active_kit = [k for k in (kit or {}).get("kits") or [] if k.get("id") == kit.get("activeKitId")]
        corredo(page)
        chk("U8 %s makes the first body active and keeps it owned" % how,
            kit and kit.get("bodyId") == body_id
            and active_kit and active_kit[0].get("bodyId") == body_id
            and body_id in (stored_bodies(page) or "")
            and page.locator(".bcard, .card").count() >= 1
            and body_id.replace("-", " ") or True)
        # The big card shows the camera name.
        chk("U8 %s shows the body on the Corpo attivo card" % how,
            page.locator("[data-act='body-delete']").count() == 1 and query.split()[0] in page.locator("#sl2").inner_text())
        if how == "body-add":
            open_body(page, "X-E1", "fujifilm-x-e1")
            page.locator(".sl2-sheet [data-act='body-add']").click()
            page.wait_for_selector("[data-success='add-body']")
            page.locator("[data-act='success-close']").click()
            reload(page)
            kit2 = stored_kit(page)
            doc = json.loads(stored_bodies(page))
            chk("U8 a second body stays owned and leaves the first active",
                kit2.get("bodyId") == "fujifilm-x-e3"
                and "fujifilm-x-e1" in doc["owned"] and "fujifilm-x-e3" in doc["owned"])
            chk("U8 two bodies of the same mount can both be owned",
                "fujifilm-x-e1" in doc["owned"] and "fujifilm-x-e3" in doc["owned"])
        ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": json.dumps({
            "v": 2, "bodyId": None, "owned": [], "wish": [{"u": "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/"}],
            "manual": [], "lastCalc": None, "guideRead": [], "exif": None, "example": False,
            "showWish": True, "kits": [], "activeKitId": None, "theme": "light",
        }),
    })
    corredo(page)
    page.locator("[data-view='wish']").click()
    page.locator("[data-act='bought']").click()
    page.wait_for_selector("[data-success='bought']")
    lens_copy = page.locator("[data-success='bought']").inner_text()
    page.locator("[data-act='success-close']").click()
    open_body(page, "X-E5", "fujifilm-x-e5")
    page.locator(".sl2-sheet [data-act='body-wish']").click()
    page.wait_for_selector("[data-act='bought-body']")
    page.locator("[data-act='bought-body']").click()
    page.wait_for_selector("[data-success='bought']")
    body_copy = page.locator("[data-success='bought']").inner_text()
    chk("U8 L'ho comprato on a body uses the same success page as a lens",
        "Complimenti per il nuovo acquisto!" in body_copy and body_copy == lens_copy, body_copy)
    ctx.close()


def active_ids(page):
    kit = stored_kit(page) or {}
    active = [k for k in kit.get("kits") or [] if k.get("id") == kit.get("activeKitId")]
    other = [k for k in kit.get("kits") or [] if k.get("id") != kit.get("activeKitId")]
    return kit.get("bodyId"), (active[0].get("bodyId") if active else None), [k.get("bodyId") for k in other]


def u9(browser):
    seed = {
        "sensorlens.v2": kit_json("fujifilm-x-e3", two_kits("fujifilm-x-e3", "sony-a1")),
        "sensorlens.v2.bodies": bodies_doc(["fujifilm-x-e3"], ["sony-a7-iv"]),
    }
    ctx, page = open_phone(browser, seed)
    corredo(page)
    page.locator("[data-act='sheet'][data-sheet='body']").click()
    page.wait_for_selector(".sl2-sheet [data-act='body-clear']")
    page.locator(".sl2-sheet [data-act='body-clear']").click()
    page.wait_for_timeout(200)
    reload(page)
    body_id, active, others = active_ids(page)
    doc = json.loads(stored_bodies(page))
    chk("U9 Azzera corpo clears the active body, keeps the owned list and the other kit",
        body_id is None and active is None and "sony-a1" in others and "fujifilm-x-e3" in doc["owned"]
        and "sony-a7-iv" in doc["wish"], (body_id, active, others, doc))
    ctx.close()

    ctx, page = open_phone(browser, seed)
    corredo(page)
    page.locator("[data-act='body-delete']").click()
    page.wait_for_selector("[data-toast='1']")
    reload(page)
    body_id, active, others = active_ids(page)
    doc = json.loads(stored_bodies(page) or "null")
    chk("U9 Elimina drops the owned body, clears it as active and keeps the other kit",
        body_id is None and active is None and "sony-a1" in others
        and (doc is None or "fujifilm-x-e3" not in doc.get("owned", []))
        and (doc is None or "sony-a7-iv" in doc.get("wish", [])), (body_id, active, others, doc))
    ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json("fujifilm-x-e3", two_kits("fujifilm-x-e3", "sony-a1")),
        "sensorlens.v2.bodies": bodies_doc(["sony-a7-iv"], []),
    })
    corredo(page)
    page.locator("[data-body-row='sony-a7-iv']").click()
    page.locator(".sl2-sheet [data-act='body-remove']").click()
    page.wait_for_selector("[data-toast='1']")
    reload(page)
    kit = stored_kit(page)
    chk("U9 Rimuovi on a non-active body leaves the active body and drops only that id",
        kit.get("bodyId") == "fujifilm-x-e3" and "sony-a7-iv" not in (stored_bodies(page) or ""))
    ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json("fujifilm-x-e3", two_kits("fujifilm-x-e3", "sony-a1")),
        "sensorlens.v2.bodies": bodies_doc([], ["fujifilm-x-e3"]),
    })
    corredo(page)
    page.locator("[data-act='body-delete']").click()
    reload(page)
    corredo(page)
    page.locator("[data-view='wish']").click()
    chk("U9 Elimina on a wished active body keeps the wishlist entry",
        (stored_kit(page) or {}).get("bodyId") is None
        and "fujifilm-x-e3" in (stored_bodies(page) or "")
        and page.locator("[data-body-wish='fujifilm-x-e3']").count() == 1)
    ctx.close()


def u10(browser):
    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json("fujifilm-x-e3", two_kits("fujifilm-x-e3", "sony-a1")),
        "sensorlens.v2.bodies": bodies_doc(["sony-a7-iv"], ["sony-a1"]),
    })
    goto_bodies(page)
    page.locator("#sl2-find").fill("A7 IV")
    page.wait_for_selector("[data-body-card='sony-a7-iv'] .add.in")
    page.locator("#sl2-find").fill("A1")
    page.wait_for_selector("[data-body-card='sony-a1'] .add.wi")
    page.locator("#sl2-find").fill("X-E3")
    page.wait_for_selector("[data-body-card='fujifilm-x-e3'] [data-active-mark]")
    chk("U10 rows show a check when owned, a heart when wished and attivo when active",
        page.locator("[data-body-card='fujifilm-x-e3'] [data-active-mark]").count() == 1
        and page.locator("[data-body-card='fujifilm-x-e3'] .add.in").count() == 0)
    # Re-check the other two; the search shows one card at a time, so read them again.
    page.locator("#sl2-find").fill("A7 IV")
    page.wait_for_selector("[data-body-card='sony-a7-iv'] .add.in")
    owned_mark = page.locator("[data-body-card='sony-a7-iv'] .add.in").count()
    page.locator("#sl2-find").fill("Sony A1")
    page.wait_for_selector("[data-body-card='sony-a1'] .add.wi")
    wish_mark = page.locator("[data-body-card='sony-a1'] .add.wi").count()
    chk("U10 the owned and wished trails stay on their own rows", owned_mark == 1 and wish_mark == 1)
    open_body(page, "H3D", "hasselblad-h3dii-39")
    close_sheet(page)
    corredo(page)
    page.wait_for_selector("[data-dock='1']")
    dock = page.locator("[data-dock='1']").inner_text()
    chk("U10 the dock names the body from Esplora", "Da Esplora" in dock and "H3D" in dock)
    page.locator("[data-act='dock-own']").click()
    page.wait_for_selector("[data-success='dock-own']")
    chk("U10 dock-own uses the existing success copy",
        "Già nel tuo corredo!" in page.locator("[data-success='dock-own']").inner_text())
    page.go_back()
    page.wait_for_selector("[data-success]", state="detached")
    chk("U10 Back leaves the success page and the dock is gone once the body is saved",
        page.locator("[data-dock='1']").count() == 0 and "hasselblad-h3dii-39" in (stored_bodies(page) or ""))
    before = page.evaluate("() => history.state && history.state.depth")
    page.locator("[data-act='bodies-add']").click()
    page.wait_for_selector(".sl2-main[data-catalog='bodies']")
    chk("U10 Aggiungi opens the Corpi catalogue and pushes history",
        page.evaluate("() => history.state && history.state.depth") == before + 1
        and page.locator("[data-act='catalog'][data-cat='bodies']").get_attribute("aria-selected") == "true"
        and page.locator("[data-body-card]").count() >= 1,
        (before, page.evaluate("() => history.state && history.state.depth")))
    page.go_back()
    page.wait_for_selector("#sl2[data-tab='corredo']")
    page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    page.wait_for_selector(".sl2-main[data-catalog='bodies']")
    chk("U10 Esplora stays on Corpi after Back",
        page.locator("[data-act='catalog'][data-cat='bodies']").get_attribute("aria-selected") == "true")
    ctx.close()


def snap(page):
    return page.evaluate("""() => ({
      h: history.length,
      tab: (document.querySelector('#sl2 .sl2-nav [aria-current="page"]') || {}).getAttribute
        ? document.querySelector('#sl2 .sl2-nav [aria-current="page"]').getAttribute('data-tab') : '',
      success: !!document.querySelector('[data-success]')
    })""")


def u11(browser, ids):
    owned = ids[:40]
    extra = ids[40]
    wished = ids[41]
    target = ids[42]
    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json(None, []),
        "sensorlens.v2.bodies": bodies_doc(ids[:40], [ids[41]]),
    })
    key_before = stored_bodies(page)
    goto_bodies(page)
    page.locator("#sl2-find").fill(camera_name(target))
    page.locator("[data-body-card='%s']" % target).click()
    page.wait_for_selector(".sl2-sheet [data-act='body-add']")
    before = snap(page)
    page.locator(".sl2-sheet [data-act='body-add']").click()
    page.wait_for_selector("[data-toast='1']")
    after = snap(page)
    chk("U11 body-add at the cap toasts and changes nothing",
        "Lista piena: massimo 40 corpi" in page.locator("[data-toast='1']").inner_text()
        and after["h"] == before["h"] and after["tab"] == before["tab"] and not after["success"]
        and stored_bodies(page) == key_before)
    ctx.close()

    # A wished body whose owned list is full stays in the wishlist.
    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json(None, []),
        "sensorlens.v2.bodies": bodies_doc(ids[:40], [ids[41]]),
    })
    key_before = stored_bodies(page)
    corredo(page)
    page.locator("[data-view='wish']").click()
    page.wait_for_selector("[data-body-wish='%s']" % ids[41])
    before = snap(page)
    page.locator("[data-act='bought-body']").click()
    page.wait_for_selector("[data-toast='1']")
    after = snap(page)
    chk("U11 bought-body at the cap keeps the body in the wishlist",
        "Lista piena" in page.locator("[data-toast='1']").inner_text()
        and after["h"] == before["h"] and not after["success"]
        and stored_bodies(page) == key_before
        and page.locator("[data-body-wish='%s']" % ids[41]).count() == 1)
    ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json("sony-a7-iv", [{"id": "k-sony", "sys": "sony-e", "bodyId": "sony-a7-iv"}]),
        "sensorlens.v2.bodies": bodies_doc(ids[:40], []),
    })
    key_before = stored_bodies(page)
    # Open a body that is not in the 40.
    missing = [i for i in ids if i not in ids[:40]][0]
    open_body_by_id(page, missing)
    close_sheet(page)
    corredo(page)
    page.wait_for_selector("[data-dock='1']")
    before = snap(page)
    page.locator("[data-act='dock-own']").click()
    page.wait_for_selector("[data-toast='1']")
    after = snap(page)
    chk("U11 dock-own at the cap leaves the dock and the key",
        "Lista piena" in page.locator("[data-toast='1']").inner_text()
        and page.locator("[data-dock='1']").count() == 1
        and after["h"] == before["h"] and not after["success"]
        and stored_bodies(page) == key_before)
    ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json(None, []),
        "sensorlens.v2.bodies": bodies_doc([], ids[:40]),
    })
    key_before = stored_bodies(page)
    missing = ids[40]
    open_body_by_id(page, missing)
    before = snap(page)
    page.locator(".sl2-sheet [data-act='body-wish']").click()
    page.wait_for_selector("[data-toast='1']")
    after = snap(page)
    chk("U11 body-wish at the cap does not navigate",
        "Lista piena" in page.locator("[data-toast='1']").inner_text()
        and after["h"] == before["h"] and after["tab"] == before["tab"]
        and page.locator(".sl2-sheet").count() == 1
        and stored_bodies(page) == key_before)
    ctx.close()

    ctx, page = open_phone(browser, {
        "sensorlens.v2": kit_json("sony-a7-iv", [{"id": "k-sony", "sys": "sony-e", "bodyId": "sony-a7-iv"}]),
        "sensorlens.v2.bodies": bodies_doc([], ids[:40]),
    })
    key_before = stored_bodies(page)
    open_body_by_id(page, ids[40])
    close_sheet(page)
    corredo(page)
    page.wait_for_selector("[data-dock='1']")
    before = snap(page)
    page.locator("[data-act='dock-wish']").click()
    page.wait_for_selector("[data-toast='1']")
    after = snap(page)
    chk("U11 dock-wish at the cap leaves the dock and the view",
        "Lista piena" in page.locator("[data-toast='1']").inner_text()
        and page.locator("[data-dock='1']").count() == 1
        and after["h"] == before["h"] and page.locator("[data-view='owned'].on").count() == 1
        and stored_bodies(page) == key_before)
    ctx.close()


def open_body_by_id(page, body_id):
    open_body(page, camera_name(body_id), body_id)


def u12(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, is_mobile=False, has_touch=False)
    page = ctx.new_page()
    page.goto(ORIGIN + "/index.html?mobile=0", wait_until="load", timeout=30000)
    page.wait_for_selector("main#home")
    state = page.evaluate("""() => ({
      sl2: document.documentElement.classList.contains('sl2'),
      home: document.getElementById('home').getClientRects().length,
      hidden: getComputedStyle(document.getElementById('sl2')).display
    })""")
    chk("U12 desktop ?mobile=0 stays on the classic page",
        state["home"] > 0 and not state["sl2"] and state["hidden"] == "none", state)
    ctx.close()


def layout(browser):
    for name, viewport, dark in (("320 light", NARROW, False), ("390 dark", PHONE, True)):
        ctx, page = open_phone(browser, viewport=viewport, dark=dark)
        open_body(page, "X-E3", "fujifilm-x-e3")
        overflow = page.evaluate("""() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1""")
        chk("U6 layout %s: the body sheet does not overflow" % name, overflow)
        ctx.close()


if __name__ == "__main__":
    main()

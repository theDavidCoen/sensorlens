#!/usr/bin/env python3
"""Phone UI observes the classic engine's catalogue responses. Plan 3.4a.

The page is served by scripts/run-tests.sh (URL). This file replaces
lenses.json and fotocamere.json with Playwright routes. It does not fetch
from the public site.
"""
import json
import os
import sys
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.environ.get("URL", "http://127.0.0.1:8765/index.html?mobile=0")
ORIGIN = f"{urlsplit(RAW).scheme}://{urlsplit(RAW).netloc}"
OK, FAIL = [], []
PHONE = {"width": 390, "height": 844}
LATER = "2026-12-20T12:00:00+01:00"
EARLIER_SAME_DAY = "2026-11-10T00:30:00+01:00"
LATER_SAME_DAY = "2026-11-10T02:00:00+01:00"
EMBED_LENS = "2026-11-10"
MID = "2026-12-01T12:00:00+01:00"
EXIF = {
    "version": 1,
    "shots": 12,
    "camera": "ILCE-6700",
    "lenses": [{
        "lensModel": "Totally Unknown Glass 13mm",
        "focalLength": 13,
        "focalLength35mm": 20,
        "fNumber": 2.8,
        "count": 4,
    }],
}


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)[:500]))


def load_json(name):
    with open(os.path.join(REPO, "site", name), encoding="utf-8") as fh:
        return json.load(fh)


BASE_L = load_json("lenses.json")
BASE_C = load_json("fotocamere.json")
BASE_LENSES = BASE_L["lenses"]
BASE_CAMS = BASE_C["cameras"]
KNOWN = dict(BASE_LENSES[0])
KNOWN_U = KNOWN["u"]
KNOWN_N = KNOWN["n"]
MARKER_LENS = dict(KNOWN)
MARKER_LENS.update({
    "b": "ZZLab",
    "n": "ZZ Test 50mm",
    "f1": 50, "f2": 50, "a1": 1.8, "a2": 1.8,
    "m": "Test Mount",
    "u": "/scheda-prodotto/zz-test-50mm/",
})
HOSTILE = dict(KNOWN)
HOSTILE.update({
    "b": "ZZLab",
    "n": 'ZZ Hostile <img onerror="alert(1)"> </script>',
    "m": "Test Mount",
    "u": "/scheda-prodotto/zz-hostile/",
})
OK_CAM = next(c for c in BASE_CAMS if c.get("st") == "ok" and c.get("sw") and c.get("sh"))
MARKER_CAM = dict(OK_CAM)
MARKER_CAM.update({
    "id": "zz-test-cam",
    "n": "ZZ Test Cam",
    "st": "ok",
    "img": "cam-img/" + ("ab" * 8) + ".webp",
})
ACTIVE_BODY = OK_CAM["id"]


def lens_doc(updated, extra=None, drop_u=None, limit=None, rename=None):
    rows = list(BASE_LENSES)
    if drop_u:
        rows = [r for r in rows if r.get("u") != drop_u]
    if rename:
        rows = [dict(r) for r in rows]
        rows[0] = dict(rows[0], n=rename)
    if extra:
        rows = [extra] + rows
    if limit is not None:
        rows = rows[:limit]
    return {"updated_at": updated, "lenses": rows}


def cam_doc(updated, extra=None, drop_id=None, limit=None, rename=None):
    rows = list(BASE_CAMS)
    if drop_id:
        rows = [r for r in rows if r.get("id") != drop_id]
    if rename:
        rows = [dict(r) for r in rows]
        rows[0] = dict(rows[0], n=rename)
    if extra:
        rows = [extra] + rows
    if limit is not None:
        rows = rows[:limit]
    return {"updated_at": updated, "cameras": rows}


def kit_json(body_id=None, owned=None):
    return json.dumps({
        "v": 2, "bodyId": body_id, "owned": owned or [], "wish": [], "manual": [],
        "lastCalc": None, "guideRead": [], "exif": None, "example": False,
        "showWish": True, "kits": [], "activeKitId": None, "theme": "light",
    })


def bodies_json(owned, wish):
    return json.dumps({"v": 1, "owned": owned, "wish": wish}, separators=(",", ":"))


class Gate:
    """Hold or answer the two catalogue files. Each request takes the next step."""

    def __init__(self, lens_steps, cam_steps):
        self.lens_steps = lens_steps
        self.cam_steps = cam_steps
        self.lens_n = 0
        self.cam_n = 0
        self.hold = False
        self.pending = []
        self.sent = []

    def install(self, page):
        page.route("**/lenses.json", lambda route: self._hit(route, "lenses"))
        page.route("**/fotocamere.json", lambda route: self._hit(route, "cameras"))

    def _step(self, kind):
        steps = self.lens_steps if kind == "lenses" else self.cam_steps
        n = self.lens_n if kind == "lenses" else self.cam_n
        return steps[min(n - 1, len(steps) - 1)]

    def _send(self, route, kind):
        step = self._step(kind)
        if step.get("hang"):
            return
        body = step.get("body")
        raw = "" if body is None else (body if isinstance(body, str) else json.dumps(body))
        status = step.get("status", 200)
        headers = {
            "Content-Type": "application/json",
            "ETag": step.get("etag", "e1"),
            "X-Lenses-State": step.get("state", "fresh"),
            "X-Lenses-Updated-At": step.get("updated", ""),
            "X-Lenses-TTL": "60",
        }
        self.sent.append((kind, status, raw, dict(headers)))
        route.fulfill(status=status, headers=headers, body=raw)

    def _hit(self, route, kind):
        if kind == "lenses":
            self.lens_n += 1
        else:
            self.cam_n += 1
        if self.hold:
            self.pending.append((kind, route))
            return
        self._send(route, kind)

    def release(self):
        self.hold = False
        waiting = self.pending
        self.pending = []
        for kind, route in waiting:
            self._send(route, kind)


def open_phone(browser, gate, seed=None, block_sw=True, clock=False, init_js=""):
    ctx = browser.new_context(
        viewport=PHONE, is_mobile=True, has_touch=True, device_scale_factor=1,
        service_workers="block" if block_sw else "allow",
    )
    errors = []
    if seed:
        ctx.add_init_script(
            """(() => {
              const seed = %s;
              Object.keys(seed).forEach(function (k) { localStorage.setItem(k, seed[k]); });
            })();""" % json.dumps(seed)
        )
    if init_js:
        ctx.add_init_script(init_js)
    page = ctx.new_page()
    page.on("pageerror", lambda err: errors.append("pageerror " + str(err)))
    page.on("console", lambda msg: errors.append(msg.type + " " + msg.text) if msg.type == "error" else None)
    if clock:
        page.clock.install(time="2026-12-16T12:00:00Z")
        # Installed after the clock: Playwright's own idle callback always reports
        # timeRemaining() = 0 and didTimeout = false, so the classic engine's indexer
        # never reaches liveStart(). This replacement still schedules through the
        # clock's setTimeout, and it grants a time slice.
        page.add_init_script("""(() => {
          var queue = [];
          var draining = false;
          function drain() {
            if (draining) return;
            draining = true;
            try {
              while (queue.length) {
                queue.shift()({ didTimeout: true, timeRemaining: function () { return 1e9; } });
              }
            } finally {
              draining = false;
            }
          }
          window.requestIdleCallback = function (cb) {
            queue.push(cb);
            drain();
            return 1;
          };
          window.cancelIdleCallback = function () {};
        })();""")
    gate.install(page)
    page.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=30000)
    page.wait_for_selector("#sl2[data-ready='1']", timeout=20000)
    return ctx, page, errors


def bad_console(errors):
    kept = []
    for line in errors:
        if "Content Security Policy" in line or line.startswith("pageerror"):
            kept.append(line)
            continue
        if "Failed to load resource" in line or "net::ERR" in line or "favicon" in line:
            continue
        kept.append(line)
    return kept


def clock_until(page, pred, seconds):
    """Advance the Playwright clock until pred() is true, at most `seconds`."""
    for _ in range(seconds):
        if pred():
            return True
        page.clock.run_for(1000)
    return bool(pred())


def set_query(page, selector, value):
    """Fill a live input. Playwright's fill fires the input event the page listens for."""
    box = page.locator(selector)
    box.wait_for(state="visible", timeout=8000)
    box.fill(value)
    # A frozen Playwright clock holds requestAnimationFrame, which is how the page paints hits.
    try:
        page.clock.run_for(250)
    except Exception:
        pass


def see_lens(page, name, timeout=12000):
    if page.locator("#sl2-q").count() == 0:
        page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    set_query(page, "#sl2-q", name)
    loc = page.locator("#sl2-hits button", has_text=name)
    try:
        loc.first.wait_for(state="visible", timeout=timeout)
        return True
    except Exception as err:
        return str(err)


def see_cam(page, timeout=12000):
    page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    page.locator("[data-act='catalog'][data-cat='bodies']").click()
    page.wait_for_selector(".sl2-main[data-catalog='bodies']")
    set_query(page, "#sl2-find", "ZZ Test Cam")
    loc = page.locator("[data-body-card='zz-test-cam']")
    try:
        loc.wait_for(state="visible", timeout=timeout)
        return True
    except Exception as err:
        return str(err)


def close_top(page):
    page.locator(".sl2-sheet [data-act='close-x'], .sl2-bar [data-act='back']").first.click()
    page.wait_for_timeout(200)


def fresh_pair(etag_l="L1", etag_c="C1", lens_extra=None, cam_extra=None, **kw):
    return (
        [{"body": lens_doc(LATER, extra=lens_extra if lens_extra is not None else MARKER_LENS, **kw),
          "etag": etag_l, "state": "fresh", "updated": LATER}],
        [{"body": cam_doc(LATER, extra=cam_extra if cam_extra is not None else MARKER_CAM),
          "etag": etag_c, "state": "fresh", "updated": LATER}],
    )


def test_static():
    app = open(os.path.join(REPO, "src", "v2", "app.js"), encoding="utf-8").read()
    boot = open(os.path.join(REPO, "src", "v2", "build_v2.py"), encoding="utf-8").read()
    page = open(os.path.join(REPO, "site", "index.html"), encoding="utf-8").read()
    chk("app.js does not fetch", "fetch(" not in app and "XMLHttpRequest" not in app)
    chk("app.js ingests each file on its own", "function ingestLenses" in app and "function ingestCameras" in app)
    idle = app.split("function catalogueIdle()", 1)[1].split("function applyPending", 1)[0]
    chk("idle predicate ignores stale detail fields",
        "S.detailU" not in idle and "S.olU" not in idle and "S.exifDraft" not in idle
        and "S.handOpen" in idle and "handDrag" in idle and 'S.sub !== "match"' in idle)
    chk("fetch wrapper lives only in the sl2 boot branch",
        "window.__sl2cat" in boot and "sl2fetch.apply" in boot and "__sl2queued" in boot)
    chk("regenerated page carries the wrapper", "window.__sl2cat" in page and "function ingestLenses" in page)


def test_startup(browser):
    lens_steps, cam_steps = fresh_pair()
    gate = Gate(lens_steps, cam_steps)
    ctx, page, errors = open_phone(browser, gate)
    try:
        chk("startup finds the marker lens with no extra reload", see_lens(page, "ZZ Test 50mm") is True)
        queued_search = page.evaluate("() => location.search")
        page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
        after_tab = page.evaluate("() => location.search")
        chk("tab change keeps the mobile query", "mobile=1" in queued_search and "mobile=1" in after_tab,
            (queued_search, after_tab))
        page.go_back()
        chk("back keeps the mobile query", "mobile=1" in page.evaluate("() => location.search"))
        chk("startup finds the marker camera", see_cam(page) is True)
        chk("startup has no console or CSP error", not bad_console(errors), bad_console(errors)[:3])
    finally:
        ctx.close()


def test_queued_before_bind(browser):
    """Hold bindCatalogue so a body that arrives first stays on the queue, then release it."""
    lens_steps, cam_steps = fresh_pair(etag_l="QL", etag_c="QC")
    gate = Gate(lens_steps, cam_steps)
    ctx, page, errors = open_phone(browser, gate, init_js="window.__sl2holdBind = true;")
    try:
        page.wait_for_function(
            "() => window.__sl2cat && window.__sl2cat.q.some(function (i) { return i.file === 'lenses'; })",
            timeout=10000,
        )
        queued = page.evaluate("() => window.__sl2queued || 0")
        chk("a body that arrives before the callback is queued", queued >= 1, queued)
        chk("the queued list is not applied yet",
            page.locator("#sl2-hits button", has_text="ZZ Test 50mm").count() == 0)
        page.evaluate("() => window.__sl2releaseBind()")
        chk("releasing the queue applies the marker lens", see_lens(page, "ZZ Test 50mm") is True)
        chk("releasing the queue applies the marker camera", see_cam(page) is True)
        chk("queue path has no console or CSP error", not bad_console(errors), bad_console(errors)[:3])
    finally:
        ctx.close()


def test_delayed(browser):
    lens_steps, cam_steps = fresh_pair(etag_l="LD", etag_c="CD")
    gate = Gate(lens_steps, cam_steps)
    gate.hold = True
    ctx, page, errors = open_phone(browser, gate)
    try:
        set_query(page, "#sl2-q", "ZZ Test")
        page.evaluate("() => { const el = document.querySelector('#sl2-q'); el.focus(); el.setSelectionRange(2, 2); }")
        chk("delayed response is not applied before it arrives",
            page.locator("#sl2-hits button", has_text="ZZ Test 50mm").count() == 0)
        gate.release()
        page.locator("#sl2-hits button", has_text="ZZ Test 50mm").first.wait_for(state="visible", timeout=12000)
        caret = page.evaluate("""() => {
          const el = document.querySelector('#sl2-q');
          return [document.activeElement === el, el && el.value, el ? el.selectionStart : null];
        }""")
        chk("typing in search does not block the refresh", True)
        chk("search keeps focus and the typed query",
            caret[0] is True and caret[1] == "ZZ Test" and caret[2] == 2, caret)
    finally:
        ctx.close()
    gate2 = Gate(*fresh_pair(etag_l="LT", etag_c="CT"))
    gate2.hold = True
    ctx, page, errors = open_phone(browser, gate2)
    try:
        page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
        page.wait_for_selector("#sl2[data-tab='guida']")
        gate2.release()
        chk("a tab change does not block the refresh", see_lens(page, "ZZ Test 50mm") is True)
        chk("delayed path has no console or CSP error", not bad_console(errors), bad_console(errors)[:3])
    finally:
        ctx.close()


def test_each_file(browser):
    cases = [
        ("404 lenses still applies cameras",
         [{"status": 404, "body": "", "etag": "x", "state": "error"}],
         [{"body": cam_doc(LATER, extra=MARKER_CAM), "etag": "c", "state": "fresh", "updated": LATER}],
         False, True),
        ("99 lenses still applies cameras",
         [{"body": lens_doc(LATER, extra=MARKER_LENS, limit=99), "etag": "s", "state": "fresh", "updated": LATER}],
         [{"body": cam_doc(LATER, extra=MARKER_CAM), "etag": "c2", "state": "fresh", "updated": LATER}],
         False, True),
        ("older lens stamp still applies cameras",
         [{"body": lens_doc("2026-01-01", extra=MARKER_LENS), "etag": "o", "state": "fresh", "updated": "2026-01-01"}],
         [{"body": cam_doc(LATER, extra=MARKER_CAM), "etag": "c3", "state": "fresh", "updated": LATER}],
         False, True),
        ("identical lens stamp and count still applies cameras",
         [{"body": lens_doc(EMBED_LENS, rename="ZZ Should Skip"), "etag": "i", "state": "fresh", "updated": EMBED_LENS}],
         [{"body": cam_doc(LATER, extra=MARKER_CAM), "etag": "c4", "state": "fresh", "updated": LATER}],
         False, True),
        ("19 cameras still applies lenses",
         [{"body": lens_doc(LATER, extra=MARKER_LENS), "etag": "l5", "state": "fresh", "updated": LATER}],
         [{"body": cam_doc(LATER, extra=MARKER_CAM, limit=19), "etag": "c5", "state": "fresh", "updated": LATER}],
         True, False),
        ("older camera stamp still applies lenses",
         [{"body": lens_doc(LATER, extra=MARKER_LENS), "etag": "l6", "state": "fresh", "updated": LATER}],
         [{"body": cam_doc("2026-01-01", extra=MARKER_CAM), "etag": "c6", "state": "fresh", "updated": "2026-01-01"}],
         True, False),
        ("identical camera stamp still applies lenses",
         [{"body": lens_doc(LATER, extra=MARKER_LENS), "etag": "l7", "state": "fresh", "updated": LATER}],
         [{"body": cam_doc(BASE_C["updated_at"], rename="ZZ Cam Skip"), "etag": "c7", "state": "fresh",
           "updated": BASE_C["updated_at"]}],
         True, False),
    ]
    for name, ls, cs, want_lens, want_cam in cases:
        gate = Gate(ls, cs)
        ctx, page, _errors = open_phone(browser, gate)
        try:
            got_l = see_lens(page, "ZZ Test 50mm", timeout=8000) is True
            got_skip = see_lens(page, "ZZ Should Skip", timeout=1500) is True
            got_c = see_cam(page, timeout=8000) is True
            chk(name, got_l is want_lens and got_c is want_cam and not got_skip,
                {"lens": got_l, "cam": got_c, "skip": got_skip})
        finally:
            ctx.close()


def test_sheet_holds_both(browser):
    gate = Gate(*fresh_pair(etag_l="B1", etag_c="B2"))
    gate.hold = True
    ctx, page, _errors = open_phone(browser, gate)
    try:
        page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
        set_query(page, "#sl2-find", "7Artisans 4mm")
        page.locator("[data-act='detail']", has_text="7Artisans 4mm").first.click()
        page.wait_for_selector(".sl2-sheet")
        gate.release()
        page.wait_for_timeout(500)
        sheet = page.locator(".sl2-sheet").inner_text()
        chk("an open detail sheet is not rewritten",
            "7Artisans" in sheet and "ZZ Test 50mm" not in sheet, sheet[:180])
        page.locator(".sl2-sheet [data-act='close-x']").click()
        page.wait_for_selector(".sl2-sheet", state="detached")
        chk("both files apply after the sheet closes",
            see_lens(page, "ZZ Test 50mm") is True and see_cam(page) is True)
    finally:
        ctx.close()


def test_stamps(browser):
    # Earlier the same calendar day than the date-only embed is rejected.
    gate = Gate(
        [{"body": lens_doc(EARLIER_SAME_DAY, extra=MARKER_LENS), "etag": "E1", "state": "fresh",
          "updated": EARLIER_SAME_DAY}],
        [{"body": cam_doc(BASE_C["updated_at"]), "etag": "E2", "state": "fresh", "updated": BASE_C["updated_at"]}],
    )
    ctx, page, _errors = open_phone(browser, gate)
    try:
        chk("same-day earlier stamp is rejected", see_lens(page, "ZZ Test 50mm", timeout=4000) is not True)
    finally:
        ctx.close()
    older = dict(MARKER_LENS, n="ZZ Older Than Applied", u="/scheda-prodotto/zz-older/")
    gate = Gate(
        [{"body": lens_doc(LATER_SAME_DAY, extra=MARKER_LENS), "etag": "E3", "state": "updating",
          "updated": LATER_SAME_DAY},
         {"body": lens_doc(EMBED_LENS, extra=older), "etag": "E4", "state": "fresh", "updated": EMBED_LENS}],
        [{"body": cam_doc(BASE_C["updated_at"]), "etag": "E5", "state": "fresh", "updated": BASE_C["updated_at"]}],
    )
    ctx, page, _errors = open_phone(browser, gate, clock=True)
    try:
        chk("the later stamp arrives", clock_until(page, lambda: gate.lens_n >= 1, 20), gate.lens_n)
        found = see_lens(page, "ZZ Test 50mm")
        chk("same-day later stamp is accepted", found is True, found)
        # One second at a time: a single long run_for does not deliver the poll's fetch.
        for _ in range(8):
            page.clock.run_for(1000)
        chk("the older follow-up was requested", gate.lens_n >= 2, gate.lens_n)
        chk("a file older than the applied stamp is rejected",
            see_lens(page, "ZZ Older Than Applied", timeout=3000) is not True)
    finally:
        ctx.close()


def test_removed_lens(browser):
    seed = {
        "sensorlens.v2": kit_json(owned=[{"u": KNOWN_U}]),
        "sensorlens.v2.bodies": bodies_json(["canon-800d"], ["sony-a7-iv"]),
    }
    before = seed["sensorlens.v2.bodies"]
    gate = Gate(
        [{"body": lens_doc(LATER, extra=MARKER_LENS, drop_u=KNOWN_U), "etag": "R1", "state": "fresh",
          "updated": LATER}],
        [{"body": cam_doc(LATER, extra=MARKER_CAM), "etag": "R2", "state": "fresh", "updated": LATER}],
    )
    gate.hold = True
    ctx, page, _errors = open_phone(browser, gate, seed=seed)
    try:
        page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
        set_query(page, "#sl2-find", "7Artisans 4mm")
        page.locator("[data-act='detail']", has_text="7Artisans 4mm").first.click()
        page.wait_for_selector(".sl2-sheet")
        stored_before = page.evaluate("() => localStorage.getItem('sensorlens.v2')")
        bodies_before = page.evaluate("() => localStorage.getItem('sensorlens.v2.bodies')")
        gate.release()
        page.wait_for_timeout(400)
        chk("refresh does not touch the open sheet", "7Artisans" in page.locator(".sl2-sheet").inner_text())
        page.locator(".sl2-sheet [data-act='close-x']").click()
        page.wait_for_selector(".sl2-sheet", state="detached")
        page.go_forward()
        page.wait_for_selector("text=Obiettivo non trovato")
        chk("the old detail link says the lens is gone",
            "Obiettivo non trovato" in page.locator("#sl2").inner_text())
        page.go_back()
        page.wait_for_selector(".sl2-sheet", state="detached")
        page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
        chk("removed lens leaves search", see_lens(page, "7Artisans 4mm", timeout=3000) is not True)
        chk("marker replaces it", see_lens(page, "ZZ Test 50mm") is True)
        stored_after = page.evaluate("() => localStorage.getItem('sensorlens.v2')")
        bodies_after = page.evaluate("() => localStorage.getItem('sensorlens.v2.bodies')")
        chk("kit storage still contains the removed id", stored_after == stored_before and KNOWN_U in stored_after,
            stored_after[:180] if stored_after else None)
        chk("body lists are unchanged by a refresh", bodies_after == bodies_before == before, bodies_after)
        page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
        chk("removed id is not shown in the kit list",
            page.locator("#sl2", has_text="7Artisans 4mm").count() == 0)
    finally:
        ctx.close()


def test_closed_sheet_does_not_block(browser):
    gate = Gate(*fresh_pair(etag_l="CL1", etag_c="CL2"))
    gate.hold = True
    ctx, page, _errors = open_phone(browser, gate)
    try:
        page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
        set_query(page, "#sl2-find", "7Artisans 4mm")
        page.locator("[data-act='detail']", has_text="7Artisans 4mm").first.click()
        page.wait_for_selector(".sl2-sheet")
        page.locator(".sl2-sheet [data-act='close-x']").click()
        page.wait_for_selector(".sl2-sheet", state="detached")
        gate.release()
        chk("a sheet that is already closed does not block the refresh", see_lens(page, "ZZ Test 50mm") is True)
    finally:
        ctx.close()


def test_flows(browser):
    # Backup sheet, Calcola step 2, quiz and recap each hold the refresh.
    flows = ["backup", "step2", "quiz", "recap"]
    for flow in flows:
        gate = Gate(*fresh_pair(etag_l="F" + flow, etag_c="G" + flow))
        gate.hold = True
        seed = None
        if flow == "recap":
            seed = {"sensorlens.v2": kit_json(owned=[{"u": KNOWN_U}])}
        ctx, page, _errors = open_phone(browser, gate, seed=seed)
        try:
            if flow == "backup":
                page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
                page.locator("[data-sheet='backup']").first.click()
                page.wait_for_selector(".sl2-sheet")
            elif flow == "step2":
                page.locator("[data-act='preset']").first.click()
                page.locator("[data-act='preset-go']").click()
                page.wait_for_selector("#sl2.nonav, #sl2[data-tab='calcola']")
            elif flow == "quiz":
                page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
                page.locator("[data-act='quiz-start']").click()
                page.wait_for_selector("[data-act='quiz-pick']")
            else:
                page.locator("#sl2 .sl2-nav [data-tab='guida']").click()
                page.locator("[data-act='quiz-start']").click()
                for _ in range(3):
                    page.locator("[data-act='quiz-pick']").first.click()
                    nxt = page.locator("[data-act='quiz-next']")
                    if nxt.count():
                        nxt.click()
                page.locator("[data-act='quiz-share']").click()
                page.wait_for_selector(".sl2-recap, [data-recap], .sl2-sheet")
            gate.release()
            page.wait_for_timeout(400)
            chk(flow + " holds the refresh while it is open",
                page.locator("#sl2-hits button", has_text="ZZ Test 50mm").count() == 0)
            if flow == "backup":
                page.locator(".sl2-sheet [data-act='close-x']").click()
                page.wait_for_selector(".sl2-sheet", state="detached")
            elif flow == "step2":
                page.go_back()
            elif flow == "quiz":
                page.go_back()
            else:
                page.locator(".sl2-recap button[data-act='recap-close']").click()
                page.wait_for_selector(".sl2-recap", state="detached")
                # The quiz result is still on screen, so the refresh stays pending.
                chk("the quiz still holds the refresh after the recap closes",
                    page.locator("#sl2-hits button", has_text="ZZ Test 50mm").count() == 0)
                page.go_back()
            chk(flow + " applies the refresh after it closes", see_lens(page, "ZZ Test 50mm") is True)
        except Exception as err:
            chk(flow + " flow did not crash", False, str(err))
        finally:
            ctx.close()


def test_scroll(browser):
    gate = Gate(*fresh_pair(etag_l="SC1", etag_c="SC2"))
    gate.hold = True
    ctx, page, _errors = open_phone(browser, gate)
    try:
        page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
        page.wait_for_selector(".sl2-scroll")
        page.evaluate("() => { document.querySelector('.sl2-scroll').scrollTop = 480; }")
        gate.release()
        page.wait_for_timeout(600)
        top = page.evaluate("() => document.querySelector('.sl2-scroll').scrollTop")
        chk("esplora keeps its scroll across a refresh", top > 200, top)
    finally:
        ctx.close()


def test_hand(browser):
    gate = Gate(*fresh_pair(etag_l="H1", etag_c="H2"))
    gate.hold = True
    ctx, page, _errors = open_phone(browser, gate)
    try:
        page.locator("[data-act='hand-toggle']").first.click()
        page.wait_for_selector("#sl2-hand-f")
        page.locator("#sl2-hand-f").fill("35")
        page.locator("#sl2-focal").dispatch_event("pointerdown", {"pointerId": 1, "button": 0, "clientX": 40, "clientY": 40})
        gate.release()
        page.wait_for_timeout(400)
        value = page.evaluate("() => document.querySelector('#sl2-hand-f').value")
        dragging = page.locator("#sl2-focal.drag").count() == 1
        chk("the manual ring keeps a half typed value", value == "35" and dragging, (value, dragging))
        page.locator("#sl2-focal").dispatch_event("pointerup", {"pointerId": 1, "button": 0, "clientX": 40, "clientY": 40})
        page.locator("[data-act='hand-toggle']").first.click()
        chk("closing the manual ring applies the refresh", see_lens(page, "ZZ Test 50mm") is True)
    finally:
        ctx.close()


def test_body_fallback(browser):
    seed = {"sensorlens.v2": kit_json(body_id=ACTIVE_BODY)}
    gate = Gate(
        [{"body": lens_doc(EMBED_LENS), "etag": "BF1", "state": "fresh", "updated": EMBED_LENS}],
        [{"body": cam_doc(LATER, drop_id=ACTIVE_BODY), "etag": "BF2", "state": "fresh", "updated": LATER}],
    )
    gate.hold = True
    ctx, page, errors = open_phone(browser, gate, seed=seed)
    try:
        before = page.evaluate("() => localStorage.getItem('sensorlens.v2')")
        gate.release()
        page.wait_for_timeout(800)
        after = page.evaluate("() => localStorage.getItem('sensorlens.v2')")
        chk("a removed active body does not rewrite storage", after == before and ACTIVE_BODY in (after or ""),
            (before or "")[:160])
        chk("a removed active body does not raise", not bad_console(errors), bad_console(errors)[:3])
    finally:
        ctx.close()


def test_hostile(browser):
    gate = Gate(
        [{"body": lens_doc(LATER, extra=HOSTILE), "etag": "HZ", "state": "fresh", "updated": LATER}],
        [{"body": cam_doc(BASE_C["updated_at"]), "etag": "HZC", "state": "fresh", "updated": BASE_C["updated_at"]}],
    )
    ctx, page, errors = open_phone(browser, gate)
    try:
        set_query(page, "#sl2-q", "ZZ Hostile")
        page.locator("#sl2-hits button", has_text="ZZ Hostile").first.wait_for(timeout=12000)
        html = page.locator("#sl2-hits button", has_text="ZZ Hostile").first.inner_html()
        text = page.locator("#sl2-hits button", has_text="ZZ Hostile").first.inner_text()
        chk("hostile lens name is text",
            "<img" in text and "<img" not in html and "</script>" in text and "<script" not in html, html[:240])
        chk("hostile name raises nothing", not [e for e in errors if e.startswith("pageerror")], errors[:3])
    finally:
        ctx.close()


def test_ol_and_exif(browser):
    gate = Gate(*fresh_pair(etag_l="OL1", etag_c="OL2"))
    gate.hold = True
    ctx, page, _errors = open_phone(browser, gate)
    try:
        page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
        page.locator("[data-act='detail']").first.click()
        page.wait_for_selector(".sl2-sheet")
        opened = page.locator("[data-act='ol-open']")
        if opened.count():
            opened.first.click()
            page.wait_for_timeout(200)
        page.go_back()
        page.wait_for_timeout(200)
        if page.locator(".sl2-sheet").count():
            page.go_back()
        gate.release()
        chk("OpticalLimits closed with Back does not block the refresh", see_lens(page, "ZZ Test 50mm") is True)
    finally:
        ctx.close()
    seed = {"sensorlens.v2": kit_json(owned=[{"u": KNOWN_U}])}
    gate = Gate(*fresh_pair(etag_l="EX1", etag_c="EX2"))
    gate.hold = True
    ctx, page, _errors = open_phone(browser, gate, seed=seed)
    try:
        page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
        page.locator("[data-sheet='exif']").click()
        page.wait_for_selector("#sl2-exif-file")
        page.locator("#sl2-exif-file").set_input_files({
            "name": "exif.json",
            "mimeType": "application/json",
            "buffer": json.dumps(EXIF).encode("utf-8"),
        })
        page.wait_for_selector("[data-sub='match'], .sl2-main")
        page.wait_for_timeout(300)
        on_match = page.evaluate("() => document.body.innerText.indexOf('Totally Unknown') >= 0")
        page.go_back()
        gate.release()
        chk("EXIF match closed with Back does not block the refresh",
            on_match and see_lens(page, "ZZ Test 50mm") is True, on_match)
    finally:
        ctx.close()


def test_clock(browser):
    # Second response, 6s of clock time later, carries the marker and stops the poll.
    old = lens_doc(EMBED_LENS)
    new = lens_doc(LATER, extra=MARKER_LENS)
    gate = Gate(
        [{"body": old, "etag": "P1", "state": "updating", "updated": EMBED_LENS},
         {"body": new, "etag": "P2", "state": "fresh", "updated": LATER}],
        [{"body": cam_doc(LATER, extra=MARKER_CAM), "etag": "PC", "state": "fresh", "updated": LATER}],
    )
    ctx, page, _errors = open_phone(browser, gate, clock=True)
    try:
        chk("the first lens request is sent", clock_until(page, lambda: gate.lens_n >= 1, 20), gate.lens_n)
        page.clock.run_for(7000)
        chk("the first poll shows the marker without a reload", see_lens(page, "ZZ Test 50mm") is True)
        lenses_at = gate.lens_n
        for _ in range(120):
            page.clock.run_for(1000)
        chk("fresh stops the poll at 2 lens requests and 1 camera request",
            gate.lens_n == 2 and lenses_at == 2 and gate.cam_n == 1,
            (gate.lens_n, gate.cam_n))
    finally:
        ctx.close()

    # Always updating: 21 requests, gaps 6, 12, ... 54 then eleven times 60s.
    gate = Gate(
        [{"body": old, "etag": "U", "state": "updating", "updated": EMBED_LENS}],
        [{"body": cam_doc(BASE_C["updated_at"]), "etag": "UC", "state": "fresh", "updated": BASE_C["updated_at"]}],
    )
    ctx, page, _errors = open_phone(browser, gate, clock=True)
    try:
        chk("updating run sends the first lens request",
            clock_until(page, lambda: gate.lens_n >= 1, 20), gate.lens_n)
        times = [0]
        # 960s, not 940: each gap is recorded up to 1s after the classic timer, and
        # twenty such gaps push the 21st request past 940s. The spacing check stays
        # within 1s, which is the plan's tolerance.
        for sec in range(1, 961):
            page.clock.run_for(1000)
            while gate.lens_n > len(times):
                times.append(sec)
            if sec % 300 == 0:
                print(f"clock {sec}s requests {gate.lens_n}")
        gaps = [times[i] - times[i - 1] for i in range(1, len(times))]
        expect = [6 * i for i in range(1, 10)] + [60] * 11
        chk("always-updating server gets 21 lens requests", gate.lens_n == 21 and len(gaps) == 20,
            (gate.lens_n, gaps))
        chk("poll gaps are 6, 12, ... 54 then eleven times 60s",
            len(gaps) == len(expect) and all(abs(a - b) <= 1 for a, b in zip(gaps, expect)),
            gaps)
        more = gate.lens_n
        for _ in range(120):
            page.clock.run_for(1000)
        chk("polling does not continue past 21", gate.lens_n == more and gate.cam_n == 1,
            (gate.lens_n, gate.cam_n))
    finally:
        ctx.close()


def test_hidden(browser):
    init = """(() => {
      window.__slHide = true;
      try {
        Object.defineProperty(Document.prototype, 'hidden', { configurable: true, get: function () { return window.__slHide; } });
        Object.defineProperty(Document.prototype, 'visibilityState', { configurable: true, get: function () { return window.__slHide ? 'hidden' : 'visible'; } });
      } catch (e) { window.__slHideFail = String(e); }
    })();"""
    old = lens_doc(EMBED_LENS)
    gate = Gate(
        [{"body": old, "etag": "H1", "state": "updating", "updated": EMBED_LENS},
         {"body": lens_doc(LATER, extra=MARKER_LENS), "etag": "H2", "state": "fresh", "updated": LATER}],
        [{"body": cam_doc(LATER, extra=MARKER_CAM), "etag": "HC", "state": "fresh", "updated": LATER}],
    )
    ctx, page, _errors = open_phone(browser, gate, clock=True, init_js=init)
    try:
        clock_until(page, lambda: gate.lens_n >= 1, 20)
        for _ in range(20):
            page.clock.run_for(1000)
        chk("a hidden page still sends the first lens and camera requests",
            gate.lens_n == 1 and gate.cam_n == 1, (gate.lens_n, gate.cam_n, page.evaluate("() => window.__slHideFail || ''")))
        page.evaluate("""() => { window.__slHide = false; document.dispatchEvent(new Event('visibilitychange')); }""")
        page.wait_for_timeout(300)
        chk("showing the page releases the waiting poll", gate.lens_n == 2, gate.lens_n)
    finally:
        ctx.close()


def test_bytes(browser):
    body = json.dumps(lens_doc(LATER, extra=MARKER_LENS))
    init = """(() => {
      window.__sl2seen = [];
      const orig = window.fetch;
      window.fetch = function () {
        const args = arguments;
        return orig.apply(this, args).then(function (res) {
          const headers = {};
          try { res.headers.forEach(function (v, k) { headers[k] = v; }); } catch (e) {}
          return res.clone().text().then(function (text) {
            window.__sl2seen.push({ status: res.status, text: text, headers: headers });
            return res;
          });
        });
      };
    })();"""
    gate = Gate(
        [{"body": body, "etag": "BY", "state": "fresh", "updated": LATER}],
        [{"body": cam_doc(BASE_C["updated_at"]), "etag": "BYC", "state": "fresh", "updated": BASE_C["updated_at"]}],
    )
    ctx, page, _errors = open_phone(browser, gate, init_js=init)
    try:
        page.wait_for_timeout(500)
        seen = page.evaluate("() => (window.__sl2seen || []).filter(s => s.text && s.text.indexOf('lenses') >= 0)")
        chk("the classic engine receives the same body and headers",
            len(seen) >= 1 and seen[0]["text"] == body and seen[0]["status"] == 200
            and seen[0]["headers"].get("x-lenses-state") == "fresh",
            None if not seen else (seen[0]["status"], seen[0]["headers"], len(seen[0]["text"]), len(body)))
    finally:
        ctx.close()


def test_offline_worker(browser):
    # An older cached file must not replace the embedded list.
    gate = Gate(
        [{"body": lens_doc("2026-11-01", extra=MARKER_LENS), "etag": "OFF", "state": "fresh", "updated": "2026-11-01"}],
        [{"body": cam_doc("2026-11-01", extra=MARKER_CAM), "etag": "OFFC", "state": "fresh", "updated": "2026-11-01"}],
    )
    ctx, page, errors = open_phone(browser, gate, block_sw=False)
    try:
        try:
            page.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.controller", timeout=8000)
        except Exception as err:
            chk("service worker controls the page", False, err)
            return
        chk("an older network file is not applied", see_lens(page, "ZZ Test 50mm", timeout=3000) is not True)
        ctx.set_offline(True)
        page.reload(wait_until="load")
        page.wait_for_selector("#sl2[data-ready='1']", timeout=20000)
        chk("an older cached file does not replace the embedded list",
            see_lens(page, "ZZ Test 50mm", timeout=3000) is not True)
        chk("offline start still shows an embedded lens", see_lens(page, "7Artisans") is True)
        chk("offline start has no CSP violation",
            not [e for e in errors if "Content Security Policy" in e], errors[:4])
    finally:
        ctx.set_offline(False)
        ctx.close()


def main():
    test_static()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        try:
            test_startup(browser)
            test_queued_before_bind(browser)
            test_delayed(browser)
            test_each_file(browser)
            test_sheet_holds_both(browser)
            test_stamps(browser)
            test_removed_lens(browser)
            test_closed_sheet_does_not_block(browser)
            test_flows(browser)
            test_scroll(browser)
            test_hand(browser)
            test_body_fallback(browser)
            test_hostile(browser)
            test_ol_and_exif(browser)
            test_bytes(browser)
            test_hidden(browser)
            test_clock(browser)
            test_offline_worker(browser)
        finally:
            browser.close()
    print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as err:
        chk("live catalogue suite crashed", False, err)
        print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
        sys.exit(1)

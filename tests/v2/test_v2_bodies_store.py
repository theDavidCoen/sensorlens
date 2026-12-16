#!/usr/bin/env python3
"""WMSE-26 storage tests S1 to S14. The page has no body-list controls yet.

Lists are seeded in localStorage. The backup sheet, the existing import,
Azzera, the example kit, body-clear and a lens add are the only controls used.
"""
import hashlib
import json
import os
import subprocess
import sys

from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIX = os.path.join(REPO, "tests", "v2", "fixtures")
RAW_URL = os.environ.get("URL", "http://127.0.0.1:8765/index.html?mobile=0")
ORIGIN = RAW_URL.split("/index.html")[0]
URL = ORIGIN + "/index.html?mobile=1"
KEY = "sensorlens.v2.bodies"
KIT_KEY = "sensorlens.v2"
OK, FAIL = [], []

KIT = open(os.path.join(FIX, "backup-2.3.0.kit.txt"), encoding="utf-8").read()
BACKUP = json.loads(open(os.path.join(FIX, "backup-2.3.0.json"), encoding="utf-8").read())
SEED = '{"v":1,"owned":["sony-a1"],"wish":["sony-a7-iv"]}'
UNKNOWN = '{"v":1,"owned":["zz-unknown-body"],"wish":["yy-also-unknown"]}'


def chk(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:300]) if (detail and not ok) else ""))
    (OK if ok else FAIL).append(name)


def doc_of(bodies):
    base = json.loads(json.dumps(BACKUP))
    if bodies is None:
        base.pop("bodies", None)
    else:
        base["bodies"] = bodies
    return base


def open_page(browser, seed=None, extra=""):
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
        device_scale_factor=1,
        service_workers="block",
    )
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    script = """(() => {
      const seed = %s;
      if (!sessionStorage.getItem('wmse26-seeded')) {
        Object.keys(seed).forEach(function (k) {
          if (seed[k] === null) localStorage.removeItem(k);
          else localStorage.setItem(k, seed[k]);
        });
        sessionStorage.setItem('wmse26-seeded', '1');
      }
      %s
    })();""" % (json.dumps(seed or {}), extra or "")
    page.add_init_script(script)
    page.goto(URL, wait_until="load")
    page.wait_for_selector("#sl2[data-ready='1']")
    page._errs = errors
    return ctx, page


def store(page):
    return page.evaluate("() => ({kit: localStorage.getItem('sensorlens.v2'), bodies: localStorage.getItem('sensorlens.v2.bodies')})")


def reload(page):
    page.reload(wait_until="load")
    page.wait_for_selector("#sl2[data-ready='1']")


def open_backup(page):
    # A held kit's backup sheet has the file input and Azzera, and no textarea.
    sheet = page.locator(".sl2-sheet[data-sheet-name='backup']")
    if sheet.count() and sheet.first.is_visible():
        return
    if page.locator(".sl2-sheet").count():
        page.locator(".sl2-sheet [data-act='close-x']").first.click()
        page.wait_for_selector(".sl2-sheet", state="detached")
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.locator(".sl2-hd [data-sheet='backup']").click()
    page.wait_for_selector(".sl2-sheet[data-sheet-name='backup']")


def import_doc(page, doc):
    raw = json.dumps(doc, separators=(",", ":"), ensure_ascii=False)
    open_backup(page)
    page.locator("#sl2-kit-file").set_input_files({
        "name": "backup.json", "mimeType": "application/json", "buffer": raw.encode("utf-8"),
    })
    page.wait_for_timeout(400)


def backup_text(page):
    open_backup(page)
    page.wait_for_selector("#sl2-backup")
    return page.locator("#sl2-backup").input_value()


def kit_fn(name):
    src = open(os.path.join(REPO, "src", "v2", "logic.js"), encoding="utf-8").read()
    key = "  function %s(" % name
    i = src.index(key)
    depth, j, quote = 0, i, ""
    while j < len(src):
        c = src[j]
        if quote:
            if c == "\\":
                j += 2
                continue
            if c == quote:
                quote = ""
            j += 1
            continue
        if c in "'\"":
            quote = c
            j += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                text = src[i:j + 1]
                return text if text.endswith("\n") else text + "\n"
        j += 1
    raise RuntimeError(name)


def main():
    logic = os.path.join(REPO, "src", "v2", "logic.js")
    unit = subprocess.run(
        ["node", "-e", r"""
const L = require(process.argv[1]);
const cases = [
  [true, {v:1, owned:["sony-a1"], wish:["sony-a7-iv"]}],
  [true, {v:1, owned:[], wish:[]}],
  [true, {v:1, owned:["sony-a1","sony-a1"], wish:["sony-a1"]}],
  [true, {v:1, owned:Array.from({length:41}, (_,i)=>"a"+String(i).padStart(2,"0")), wish:[]}],
  [false, {v:2, owned:["sony-a1"], wish:[]}],
  [false, {owned:["sony-a1"], wish:[]}],
  [false, "x"], [false, []], [false, null], [false, 7],
  [false, JSON.parse('{"v":1,"owned":[],"wish":[],"__proto__":1}')],
  [false, {v:1, owned:["BAD"], wish:[]}],
  [false, {v:1, owned:["sony-a1"], wish:[1]}],
];
let bad = 0;
for (const [want, raw] of cases) {
  const got = L.isValidBodiesSection(raw);
  if (got !== want) { bad++; console.log("UNIT", JSON.stringify(raw).slice(0,80), got, want); }
}
const hostile = L.parseBodies('{"v":1,"owned":["BAD","sony-a1","sony-a1"],"wish":["sony-a1","sony-a7-iv"]}');
if (JSON.stringify(hostile) !== '{"v":1,"owned":["sony-a1"],"wish":["sony-a7-iv"]}') { bad++; console.log("PARSE", JSON.stringify(hostile)); }
if (L.serializeBodies({v:1, owned:[], wish:[]}) !== "") { bad++; console.log("EMPTY SERIAL"); }
if (L.BODIES_KEY !== "sensorlens.v2.bodies" || L.BODIES_MAX !== 40) { bad++; console.log("CONST"); }
console.log(bad ? ("UNIT FAIL "+bad) : "UNIT OK");
process.exit(bad ? 1 : 0);
""", logic],
        capture_output=True, text=True,
    )
    chk("S6 unit isValidBodiesSection and parseBodies", unit.returncode == 0, (unit.stdout + unit.stderr)[-300:])

    app = open(os.path.join(REPO, "src", "v2", "app.js"), encoding="utf-8").read()
    start = app.index("  function saveBodies(")
    end = app.index("  function ", start + 10)
    body = app[start:end]
    chk("S8 saveBodies source has no holdStores", "holdStores" not in body and "storageSet" in body and "storageRemove" in body, body[:200])

    want = {
        "emptyKit": "002f80f47f7edb33634d02dbc8f450438a79b702569986e1c0d61049237083dc",
        "parseKit": "797192622c9075ac508af2f22696538859e8caf534c9433fb7bb5b56dfaab03c",
        "stampKits": "4c8178c651113c9380eb18ca2f6f56af07a1c93e5c24b4dd2b4d92ee9f55b4ea",
        "serializeKit": "ed37d34f9a38e812f4275db810c4e5da02ffd3df8f48289fa9a20a2deb90cbe7",
    }
    hashes = {n: hashlib.sha256(kit_fn(n).encode()).hexdigest() for n in want}
    chk("S11 the four kit functions have the ddb62d3 source hash", hashes == want, hashes)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME") or None)
        s1(browser)
        s2(browser)
        s3(browser)
        s4(browser)
        s5(browser)
        s6(browser)
        s7(browser)
        s8(browser)
        s9(browser)
        s10(browser)
        s12(browser)
        s13(browser)
        s14(browser)
        browser.close()
    print("%d PASS, %d FAIL" % (len(OK), len(FAIL)))
    if FAIL:
        print("FAILED: " + ", ".join(FAIL))
    return 1 if FAIL else 0


def s1(browser):
    ctx, page = open_page(browser, {KIT_KEY: '{"v":2,"theme":"light"}'})
    import_doc(page, BACKUP)
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('fujifilm-x-e3') >= 0")
    st = store(page)
    chk("S1 fixture import leaves no bodies key", st["bodies"] is None, st["bodies"])
    chk("S1 fixture import keeps the kit string", st["kit"] == KIT, (st["kit"] or "")[:180])
    chk("S1 fixture import shows no error", page.locator("[data-backup-error]").count() == 0)
    chk("S1 no page error", not page._errs, page._errs[:1])
    ctx.close()


def s2(browser):
    ctx, page = open_page(browser, {KIT_KEY: KIT}, """
      const orig = Storage.prototype.setItem;
      window.__slWrites = [];
      Storage.prototype.setItem = function (k, v) {
        window.__slWrites.push(String(k));
        return orig.call(this, k, v);
      };
    """)
    writes = page.evaluate("() => window.__slWrites.slice()")
    st = store(page)
    chk("S2 open writes neither sensorlens.v2 nor the bodies key", KIT_KEY not in writes and KEY not in writes, writes)
    chk("S2 stored kit is unchanged on open", st["kit"] == KIT and st["bodies"] is None)
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    chk("S2 the active body is drawn from the kit", page.locator("[data-active-body='1']").count() == 1 and "X-E3" in page.locator("#sl2").inner_text())
    page.locator("#sl2 .sl2-nav [data-tab='calcola']").click()
    page.locator("[data-act='theme']").click()
    page.locator("[data-act='theme']").click()
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('\"theme\":\"light\"') >= 0")
    st = store(page)
    chk("S2 a later save writes serializeKit(parseKit(fixture))", st["kit"] == KIT and st["bodies"] is None, (st["kit"] or "")[:120])
    ctx.close()


def s3(browser):
    ctx, page = open_page(browser, {KIT_KEY: KIT})
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.locator("[data-sheet='backup']").click()
    page.wait_for_selector("#sl2-backup")
    text = page.locator("#sl2-backup").input_value()
    chk("S3 no body activity leaves the key absent and the backup without bodies",
        store(page)["bodies"] is None and "bodies" not in json.loads(text))
    ctx.close()


def s4(browser):
    ctx, page = open_page(browser, {KIT_KEY: KIT, KEY: SEED})
    text = backup_text(page)
    page.locator("[data-act='copy-backup']").click()
    page.wait_for_selector("text=Copiato!")
    doc = json.loads(text)
    chk("S4 Copia JSON bodies is last and equals the stored key",
        list(doc.keys())[-1] == "bodies" and json.dumps(doc["bodies"], separators=(",", ":")) == SEED == store(page)["bodies"],
        list(doc.keys())[-3:])
    page.locator("[data-act='reset']").click()
    page.wait_for_function("() => !localStorage.getItem('sensorlens.v2.bodies')")
    chk("S4 Azzera removes the key", store(page)["bodies"] is None)
    import_doc(page, json.loads(text))
    page.wait_for_function("() => localStorage.getItem('sensorlens.v2.bodies')")
    reload(page)
    st = store(page)
    chk("S4 import restores the key byte for byte", st["bodies"] == SEED and "fujifilm-x-e3" in (st["kit"] or ""), st["bodies"])
    ctx.close()


def s5(browser):
    good = ["g" + str(i).zfill(2) for i in range(40)]
    bad_then = ["BAD" + str(i) for i in range(40)] + good
    cases = [
        ("not json", "{{{", None),
        ("v2", '{"v":2,"owned":["sony-a1"],"wish":[]}', None),
        ("proto", '{"v":1,"owned":["sony-a1"],"wish":[],"__proto__":1}', None),
        ("non-strings", '{"v":1,"owned":[1,null,"sony-a1",{}],"wish":[true,"sony-a7-iv"]}', {"v": 1, "owned": ["sony-a1"], "wish": ["sony-a7-iv"]}),
        ("10000", json.dumps({"v": 1, "owned": ["n" + str(i) for i in range(10000)], "wish": []}), {"v": 1, "owned": ["n" + str(i) for i in range(40)], "wish": []}),
        ("bad chars", '{"v":1,"owned":["SONY","a b","__proto__","sony-a1"],"wish":["X"]}', {"v": 1, "owned": ["sony-a1"], "wish": []}),
        ("duplicates", '{"v":1,"owned":["sony-a1","sony-a1"],"wish":["sony-a7-iv","sony-a7-iv"]}', {"v": 1, "owned": ["sony-a1"], "wish": ["sony-a7-iv"]}),
        ("overlap", '{"v":1,"owned":["sony-a1"],"wish":["sony-a1","sony-a7-iv"]}', {"v": 1, "owned": ["sony-a1"], "wish": ["sony-a7-iv"]}),
        ("40 bad then 40 good", json.dumps({"v": 1, "owned": bad_then, "wish": []}), {"v": 1, "owned": good, "wish": []}),
    ]
    for name, raw, expect in cases:
        ctx, page = open_page(browser, {KIT_KEY: KIT, KEY: raw})
        text = backup_text(page)
        doc = json.loads(text)
        got = doc.get("bodies")
        st = store(page)
        chk("S5 %s parses to the clean lists and leaves the kit untouched" % name,
            got == expect and st["kit"] == KIT and not page._errs, (got, page._errs[:1]))
        ctx.close()


def s6(browser):
    proto = json.loads('{"v":1,"owned":["sony-a1"],"wish":[],"__proto__":1}')
    bad_el = {"v": 1, "owned": ["sony-a1", "BAD"], "wish": []}
    many = ["a" + str(i).zfill(2) for i in range(41)]
    valid_norm = {"v": 1, "owned": many + ["sony-a1"], "wish": ["sony-a1", "sony-a7-iv"]}
    cases = [
        ("i v2", {"v": 2, "owned": ["sony-a1"], "wish": []}, SEED),
        ("ii no v", {"owned": ["sony-a1"], "wish": []}, SEED),
        ("iii string", "x", SEED),
        ("iii array", [], SEED),
        ("iii null", None, SEED),
        ("iii number", 7, SEED),
        ("iii proto", proto, SEED),
        ("iii bad element", bad_el, SEED),
        ("iv empty", {"v": 1, "owned": [], "wish": []}, None),
        ("v absent", None, SEED),
        ("normalised", valid_norm, None),
    ]
    for name, bodies, want in cases:
        ctx, page = open_page(browser, {KIT_KEY: '{"v":2,"theme":"light"}', KEY: SEED})
        import_doc(page, doc_of(bodies))
        page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('fujifilm-x-e3') >= 0")
        st = store(page)
        reload(page)
        st2 = store(page)
        if name == "normalised":
            parsed = json.loads(st2["bodies"])
            ok = parsed["owned"][:40] == many[:40] and parsed["owned"][-1:] != ["sony-a1"] and "sony-a1" not in parsed["wish"] and parsed["wish"] == ["sony-a7-iv"] and len(parsed["owned"]) == 40
            chk("S6 a valid section with duplicates, overlap and 41 ids is normalised", ok and st["bodies"] == st2["bodies"], parsed)
        elif name == "v absent":
            chk("S6 (v) a 2.3.0 backup leaves the key byte-equal", st["bodies"] == SEED and st2["bodies"] == SEED and st["kit"] == KIT, st["bodies"])
        else:
            chk("S6 (%s) leaves the key as specified and imports the kit" % name,
                st["bodies"] == want and st2["bodies"] == want and "fujifilm-x-e3" in (st["kit"] or ""), st["bodies"])
        ctx.close()


def s7(browser):
    ctx, page = open_page(browser, {KIT_KEY: KIT, KEY: UNKNOWN})
    page.locator("#sl2 .sl2-nav [data-tab='esplora']").click()
    page.locator("[data-act='detail']:not(:has(.add.in))").first.click()
    page.locator("[data-act='add-owned']").click()
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').length > %d" % len(KIT))
    chk("S7 an unknown id stays after a lens save", store(page)["bodies"] == UNKNOWN)
    text = backup_text(page)
    import_doc(page, json.loads(text))
    page.wait_for_timeout(400)
    reload(page)
    chk("S7 an unknown id stays after importing the page backup and a reload", store(page)["bodies"] == UNKNOWN, store(page)["bodies"])
    ctx.close()


def s8(browser):
    ctx, page = open_page(browser, {KIT_KEY: "NOT-JSON"})
    chk("S8 an unreadable kit is kept and copied",
        store(page)["kit"] == "NOT-JSON" and page.evaluate("() => localStorage.getItem('sensorlens.v2.unreadable')") == "NOT-JSON"
        and page.locator("[data-hold='1']").count() == 1)
    ctx.close()
    ctx, page = open_page(browser, {KIT_KEY: KIT})
    page.locator("[data-act='theme']").click()
    page.wait_for_timeout(300)
    mirrored = page.evaluate("""() => new Promise((resolve) => {
      const req = indexedDB.open('sensorlens-v2', 1);
      req.onsuccess = () => {
        const tx = req.result.transaction('kit', 'readonly');
        const g = tx.objectStore('kit').get('state');
        g.onsuccess = () => resolve(g.result && g.result.bodyId);
      };
      req.onerror = () => resolve(null);
    })""")
    chk("S8 the IndexedDB mirror still stores the kit", mirrored == "fujifilm-x-e3", mirrored)
    ctx.close()


def s9(browser):
    ctx, page = open_page(browser, {KIT_KEY: KIT, KEY: SEED})
    open_backup(page)
    page.locator(".sl2-sheet [data-act='reset']").click()
    page.wait_for_function("() => !localStorage.getItem('sensorlens.v2.bodies')")
    chk("S9 resetKit clears the key when no hold is on", store(page)["bodies"] is None and "fujifilm-x-e3" not in (store(page)["kit"] or ""))
    ctx.close()
    ctx, page = open_page(browser, {KIT_KEY: '{"v":2,"theme":"light"}', KEY: UNKNOWN})
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.wait_for_selector("[data-empty='1']")
    page.locator("[data-act='example']").click()
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('\"example\":true') >= 0")
    chk("S9 loadExample leaves the key byte-equal", store(page)["bodies"] == UNKNOWN, store(page)["bodies"])
    reload(page)
    chk("S9 loadExample leaves the key after a reload", store(page)["bodies"] == UNKNOWN)
    ctx.close()


def s10(browser):
    ids = ["c" + str(i).zfill(2) for i in range(41)]
    raw = json.dumps({"v": 1, "owned": ids, "wish": ids})
    ctx, page = open_page(browser, {KIT_KEY: KIT, KEY: raw})
    text = backup_text(page)
    doc = json.loads(text)
    chk("S10 a seeded list of 41 keeps the first 40 and 40 plus 40 fits",
        doc["bodies"]["owned"] == ids[:40] and doc["bodies"]["wish"] == [] and len(text) < 256 * 1024, len(text))
    imported = {"v": 1, "owned": ids, "wish": ["w" + str(i).zfill(2) for i in range(41)]}
    import_doc(page, doc_of(imported))
    page.wait_for_timeout(400)
    got = json.loads(store(page)["bodies"])
    chk("S10 an imported list of 41 keeps the first 40", got["owned"] == ids[:40] and got["wish"] == ["w" + str(i).zfill(2) for i in range(40)], got["wish"][:2])
    ctx.close()


def s12(browser):
    both = '{"v":1,"owned":["fujifilm-x-e3"],"wish":[]}'
    for name, seed in (("active and owned", {KIT_KEY: KIT, KEY: both}), ("active and in no list", {KIT_KEY: KIT})):
        ctx, page = open_page(browser, seed, """
          const orig = Storage.prototype.setItem;
          window.__slWrites = [];
          Storage.prototype.setItem = function (k, v) {
            window.__slWrites.push(String(k));
            return orig.call(this, k, v);
          };
        """)
        writes = page.evaluate("() => window.__slWrites.slice()")
        chk("S12 %s writes no storage on open" % name, KIT_KEY not in writes and KEY not in writes, writes)
        ctx.close()


def s13(browser):
    ctx, page = open_page(browser, {KIT_KEY: KIT, KEY: '{"v":1,"owned":[],"wish":["fujifilm-x-e3"]}'})
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.locator("[data-sheet='body']").click()
    page.locator(".sl2-sheet button[data-act='body-clear']").click()
    page.wait_for_timeout(300)
    def kit_ids(raw):
        doc = json.loads(raw)
        return doc.get("bodyId"), {k["id"]: k.get("bodyId") for k in doc.get("kits") or []}
    body_id, kits = kit_ids(store(page)["kit"])
    chk("S13 body-clear nulls the active body and keeps the other kit and the wish",
        body_id is None and kits.get("k-fujix") is None and kits.get("k-migrated") == "sony-a6700"
        and store(page)["bodies"] == '{"v":1,"owned":[],"wish":["fujifilm-x-e3"]}', (body_id, kits))
    reload(page)
    body_id, kits = kit_ids(store(page)["kit"])
    chk("S13 body-clear stays cleared after a reload",
        body_id is None and kits.get("k-fujix") is None and kits.get("k-migrated") == "sony-a6700"
        and json.loads(store(page)["bodies"])["wish"] == ["fujifilm-x-e3"], (body_id, kits))
    ctx.close()


def hold_seed(bad=True):
    seed = {KEY: UNKNOWN}
    if bad:
        seed[KIT_KEY] = "NOT-JSON"
    else:
        seed[KIT_KEY] = '{"v":2,"theme":"light"}'
    return seed


REFUSE = """
  Object.keys(localStorage).forEach(function (k) {
    if (k.indexOf('sensorlens.v2.unreadable') === 0) localStorage.removeItem(k);
  });
  const orig = Storage.prototype.setItem;
  Storage.prototype.setItem = function (k, v) {
    if (String(k).indexOf('sensorlens.v2.unreadable') === 0) return;
    return orig.call(this, k, v);
  };
"""


def s14(browser):
    ctx, page = open_page(browser, hold_seed(True))
    before = store(page)
    unread = page.evaluate("() => localStorage.getItem('sensorlens.v2.unreadable')")
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.wait_for_selector("[data-empty='1']")
    page.locator("[data-act='example']").click()
    page.wait_for_timeout(400)
    st = store(page)
    chk("S14 (a) the example tap leaves the key, the held kit and the unreadable copy",
        st["bodies"] == UNKNOWN and st["kit"] == "NOT-JSON" and page.evaluate("() => localStorage.getItem('sensorlens.v2.unreadable')") == unread
        and page.locator("[data-hold='1']").count() == 1, st["kit"])
    reload(page)
    chk("S14 (a) a reload shows the hold again and the key is unchanged",
        store(page)["bodies"] == UNKNOWN and store(page)["kit"] == "NOT-JSON" and page.locator("[data-hold='1']").count() == 1)
    ctx.close()

    ctx, page = open_page(browser, hold_seed(False))
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.locator("[data-act='example']").click()
    page.wait_for_timeout(400)
    chk("S14 (b) the example tap on a readable kit leaves the key", store(page)["bodies"] == UNKNOWN)
    reload(page)
    chk("S14 (b) the key is still there after a reload", store(page)["bodies"] == UNKNOWN)
    ctx.close()

    ctx, page = open_page(browser, hold_seed(True))
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.locator("[data-act='example']").click()
    page.wait_for_selector("[data-example='1']")
    page.locator("[data-example='1'] [data-act='reset']").click()
    page.wait_for_timeout(400)
    st = store(page)
    chk("S14 (c) Azzera on a safe-copy hold releases the hold, saves an empty kit and keeps the key",
        page.locator("[data-hold='1']").count() == 0 and st["bodies"] == UNKNOWN and st["kit"] and "NOT-JSON" not in st["kit"], (st["kit"] or "")[:80])
    ctx.close()

    ctx, page = open_page(browser, hold_seed(True), REFUSE)
    chk("S14 (d) the unsafe hold prompt is up before any step",
        page.locator("[data-hold='1']").count() == 1 and "non è entrata" in page.locator("[data-hold='1']").inner_text())
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    open_backup(page)
    page.locator(".sl2-sheet [data-act='reset']").click()
    page.wait_for_selector("[data-hold-ask='1']")
    chk("S14 (d) Azzera only asks and the key stays", store(page)["bodies"] == UNKNOWN and store(page)["kit"] == "NOT-JSON")
    page.locator("[data-act='hold-no']").click()
    page.wait_for_timeout(200)
    chk("S14 (d) hold-no changes nothing", store(page)["bodies"] == UNKNOWN and page.locator("[data-hold-ask='1']").count() == 0)
    open_backup(page)
    page.locator("#sl2-kit-file").set_input_files({
        "name": "b.json", "mimeType": "application/json",
        "buffer": json.dumps(BACKUP, separators=(",", ":")).encode("utf-8"),
    })
    page.wait_for_selector("[data-hold-ask='1']")
    chk("S14 (d) a file import only asks", store(page)["bodies"] == UNKNOWN and store(page)["kit"] == "NOT-JSON")
    page.locator("[data-act='hold-no']").click()
    ctx.close()

    ctx, page = open_page(browser, hold_seed(True), REFUSE)
    page.locator("[data-act='restart-hold']").click()
    page.locator("[data-act='hold-yes']").click()
    page.wait_for_function("() => !localStorage.getItem('sensorlens.v2.bodies')")
    chk("S14 (d2) hold-yes after Ricomincia removes the key", store(page)["bodies"] is None and store(page)["kit"] != "NOT-JSON")
    reload(page)
    chk("S14 (d2) the key stays gone after a reload", store(page)["bodies"] is None)
    ctx.close()

    empty = {"v": 1, "owned": [], "wish": []}
    ctx, page = open_page(browser, hold_seed(True))
    import_doc(page, doc_of(empty))
    page.wait_for_function("() => !localStorage.getItem('sensorlens.v2.bodies')")
    chk("S14 (e1) a safe-copy import of an empty section removes the key", store(page)["bodies"] is None and "fujifilm-x-e3" in (store(page)["kit"] or ""))
    ctx.close()
    ctx, page = open_page(browser, hold_seed(True))
    import_doc(page, doc_of({"v": 1, "owned": ["sony-a1"], "wish": []}))
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2.bodies') || '').indexOf('sony-a1') >= 0")
    chk("S14 (e1) a safe-copy import with a bodies section replaces the lists",
        json.loads(store(page)["bodies"])["owned"] == ["sony-a1"])
    ctx.close()
    ctx, page = open_page(browser, hold_seed(True))
    import_doc(page, BACKUP)
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('fujifilm-x-e3') >= 0")
    chk("S14 (e2) a safe-copy 2.3.0 import replaces the kit and keeps the key",
        store(page)["bodies"] == UNKNOWN and store(page)["kit"] == KIT)
    ctx.close()

    ctx, page = open_page(browser, hold_seed(True), REFUSE)
    open_backup(page)
    page.locator("#sl2-kit-file").set_input_files({
        "name": "b.json", "mimeType": "application/json",
        "buffer": json.dumps(doc_of({"v": 1, "owned": ["sony-a1"], "wish": []}), separators=(",", ":")).encode(),
    })
    page.wait_for_selector("[data-hold-ask='1']")
    chk("S14 (e3) an unsafe import asks and the key stays", store(page)["bodies"] == UNKNOWN)
    page.locator("[data-act='hold-yes']").click()
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2.bodies') || '').indexOf('sony-a1') >= 0")
    chk("S14 (e3) hold-yes imports a bodies section", json.loads(store(page)["bodies"])["owned"] == ["sony-a1"])
    ctx.close()
    ctx, page = open_page(browser, hold_seed(True), REFUSE)
    open_backup(page)
    page.locator("#sl2-kit-file").set_input_files({
        "name": "b.json", "mimeType": "application/json",
        "buffer": json.dumps(BACKUP, separators=(",", ":")).encode(),
    })
    page.wait_for_selector("[data-hold-ask='1']")
    page.locator("[data-act='hold-yes']").click()
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('fujifilm-x-e3') >= 0")
    chk("S14 (e3) hold-yes of a 2.3.0 backup keeps the key", store(page)["bodies"] == UNKNOWN and store(page)["kit"] == KIT)
    ctx.close()

    ctx, page = open_page(browser, {KIT_KEY: '{"v":2,"theme":"light"}', KEY: UNKNOWN})
    import_doc(page, BACKUP)
    page.wait_for_function("() => (localStorage.getItem('sensorlens.v2') || '').indexOf('fujifilm-x-e3') >= 0")
    chk("S14 (e4) no hold, a 2.3.0 backup leaves the key byte-equal", store(page)["bodies"] == UNKNOWN and store(page)["kit"] == KIT)
    ctx.close()

    f_cases = [
        ("i", {"v": 2, "owned": ["sony-a1"], "wish": []}, False),
        ("ii", {"owned": ["sony-a1"], "wish": []}, False),
        ("iii", "x", False),
        ("iv", {"v": 1, "owned": [], "wish": []}, True),
        ("v", None, False),
    ]
    for label, bodies, removes in f_cases:
        for unsafe in (False, True):
            ctx, page = open_page(browser, hold_seed(True), REFUSE if unsafe else "")
            if unsafe:
                open_backup(page)
                page.locator("#sl2-kit-file").set_input_files({
                    "name": "b.json", "mimeType": "application/json",
                    "buffer": json.dumps(doc_of(bodies), separators=(",", ":")).encode(),
                })
                page.wait_for_selector("[data-hold-ask='1']")
                chk("S14 (f) %s unsafe prompt keeps the key" % label, store(page)["bodies"] == UNKNOWN)
                page.locator("[data-act='hold-yes']").click()
            else:
                import_doc(page, doc_of(bodies))
            page.wait_for_timeout(400)
            got = store(page)["bodies"]
            if removes:
                chk("S14 (f) (%s) %s removes the key" % (label, "unsafe" if unsafe else "safe"), got is None, got)
            else:
                chk("S14 (f) (%s) %s leaves the key byte-equal" % (label, "unsafe" if unsafe else "safe"), got == UNKNOWN, got)
            ctx.close()


if __name__ == "__main__":
    sys.exit(main())

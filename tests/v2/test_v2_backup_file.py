#!/usr/bin/env python3
"""Salva file writes backupJson() and the import rule I18 is unchanged. Plan 3.10.

The page is served by scripts/run-tests.sh (URL). This file does not fetch
from the public site.
"""
import json
import os
import re
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.environ.get("URL", "http://127.0.0.1:8765/index.html?mobile=0")
ORIGIN = f"{urlsplit(RAW).scheme}://{urlsplit(RAW).netloc}"
OUT = os.environ.get("OUT", os.path.join(REPO, ".test-output"))
OK, FAIL = [], []
NAME_RE = re.compile(r"^sensorlens-corredo-\d{4}-\d{2}-\d{2}\.json$")
WISH_U = "/scheda-prodotto/viltrox-af-16mm-f1-8/"
OWNED_U = "/scheda-prodotto/7artisans-4mm-f2-8/"


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)[:500]))


def kit_doc():
    return {
        "v": 2,
        "bodyId": "sony-a6700",
        "owned": [{"u": OWNED_U}],
        "wish": [{"u": WISH_U}],
        "manual": [],
        "theme": "dark",
        "kits": [{"id": "k-a", "bodyId": "sony-a6700", "sys": "sony-e"}],
        "activeKitId": "k-a",
    }


def extra_doc():
    return {
        "streak": {"last": "2026-12-03", "n": 4},
        "targets": {WISH_U: 350},
        "marks": [],
        "quizSeen": [],
        "calcs": [],
        "lastExample": "",
        "exampleOrder": [],
    }


def bodies_doc(owned, wish):
    return {"v": 1, "owned": owned, "wish": wish}


def seed_script(kit, extra, bodies):
    return (
        "localStorage.setItem('sensorlens.v2', %s);"
        "localStorage.setItem('sensorlens.v2.extra', %s);"
        "localStorage.setItem('sensorlens.v2.bodies', %s);"
    ) % (
        json.dumps(json.dumps(kit)),
        json.dumps(json.dumps(extra)),
        json.dumps(json.dumps(bodies, separators=(",", ":"))),
    )


def open_phone(browser, viewport, script):
    ctx = browser.new_context(
        viewport=viewport, is_mobile=True, has_touch=True, device_scale_factor=1,
        service_workers="block", accept_downloads=True,
    )
    if script:
        ctx.add_init_script(script)
    page = ctx.new_page()
    page.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=30000)
    page.wait_for_selector("#sl2[data-ready='1']", timeout=20000)
    return ctx, page


def open_backup(page):
    page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
    page.locator("[data-sheet='backup']").click()
    page.wait_for_selector("#sl2-backup")


def layout_problems(page):
    return page.evaluate("""() => {
      const ta = document.querySelector('#sl2-backup');
      const copy = document.querySelector("[data-act='copy-backup']");
      const save = document.querySelector("[data-act='save-backup']");
      const label = document.querySelector('#sl2-kit-file') && document.querySelector('#sl2-kit-file').closest('label');
      const reset = document.querySelector("[data-act='reset']");
      const bar = document.querySelector('.sl2-sbar');
      const nodes = [copy, save, label, reset];
      const problems = [];
      if (!ta || ta.getBoundingClientRect().height < 40) problems.push('textarea');
      nodes.forEach((n, i) => {
        if (!n) { problems.push('missing ' + i); return; }
        const r = n.getBoundingClientRect();
        if (r.width < 8 || r.height < 8) problems.push('tiny ' + i);
        if (r.top < 0 || r.bottom > window.innerHeight + 1 || r.left < -1 || r.right > window.innerWidth + 1) {
          problems.push('offscreen ' + i + ' ' + Math.round(r.top) + ',' + Math.round(r.bottom));
        }
      });
      if (ta && bar) {
        const tr = ta.getBoundingClientRect();
        const br = bar.getBoundingClientRect();
        if (tr.bottom > br.top + 1) problems.push('textarea under the bar');
      }
      return problems;
    }""")


def stored_bodies(page):
    return page.evaluate("() => localStorage.getItem('sensorlens.v2.bodies')")


def import_file(page, payload):
    open_backup(page)
    page.locator("#sl2-kit-file").set_input_files({
        "name": "kit.json",
        "mimeType": "application/json",
        "buffer": payload if isinstance(payload, bytes) else payload.encode("utf-8"),
    })
    page.wait_for_selector(".sl2-sheet", state="detached")


def main():
    os.makedirs(OUT, exist_ok=True)
    owned_bodies = ["sony-a6700"]
    wish_bodies = ["canon-r6"]
    bodies = bodies_doc(owned_bodies, wish_bodies)
    script = seed_script(kit_doc(), extra_doc(), bodies)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        try:
            ctx, page = open_phone(browser, {"width": 390, "height": 844}, script)
            open_backup(page)
            page.screenshot(path=os.path.join(OUT, "backup-file-dark.png"))
            shown = page.locator("#sl2-backup").input_value()
            expected_name = page.evaluate("""() => {
              var d = new Date();
              function z(n) { return (n < 10 ? "0" : "") + n; }
              return "sensorlens-corredo-" + d.getFullYear() + "-" + z(d.getMonth() + 1) + "-" + z(d.getDate()) + ".json";
            }""")
            with page.expect_download() as caught:
                page.locator("[data-act='save-backup']").click()
            download = caught.value
            name = download.suggested_filename
            raw = download.path().read_bytes() if hasattr(download.path(), "read_bytes") else open(download.path(), "rb").read()
            text = raw.decode("utf-8")
            chk("Salva file suggests today's file name", name == expected_name and NAME_RE.match(name) is not None,
                (name, expected_name))
            chk("Salva file saves the backup text", text == shown, (len(text), len(shown)))
            chk("the saved backup is far below the 256 KB import limit", 0 < len(raw) < 32 * 1024, len(raw))
            parsed = json.loads(text)
            chk("the saved backup carries the body lists",
                parsed.get("bodies") == bodies and parsed.get("theme") == "dark"
                and parsed.get("targets", {}).get(WISH_U) == 350, parsed.get("bodies"))
            page.locator("[data-act='reset']").click()
            page.wait_for_selector(".sl2-sheet", state="detached")
            chk("Azzera corredo removes the body lists key", stored_bodies(page) in (None, ""), stored_bodies(page))
            ctx.close()

            ctx, page = open_phone(browser, {"width": 390, "height": 844}, "")
            import_file(page, raw)
            kit = json.loads(page.evaluate("() => localStorage.getItem('sensorlens.v2')"))
            extra = json.loads(page.evaluate("() => localStorage.getItem('sensorlens.v2.extra')"))
            chk("importing the saved file restores the kit, the target and the theme",
                any(row.get("u") == OWNED_U for row in kit.get("owned", []))
                and any(row.get("u") == WISH_U for row in kit.get("wish", []))
                and kit.get("theme") == "dark"
                and extra.get("targets", {}).get(WISH_U) == 350, kit.get("theme"))
            chk("importing the saved file restores both body lists",
                stored_bodies(page) == json.dumps(bodies, separators=(",", ":")), stored_bodies(page))
            ctx.close()

            def mutated(edit):
                doc = json.loads(text)
                edit(doc)
                return json.dumps(doc).encode("utf-8")

            ctx, page = open_phone(browser, {"width": 390, "height": 844}, script)
            before = stored_bodies(page)
            import_file(page, mutated(lambda doc: doc.pop("bodies", None)))
            chk("a file without bodies leaves both lists untouched", stored_bodies(page) == before, stored_bodies(page))
            ctx.close()

            ctx, page = open_phone(browser, {"width": 390, "height": 844}, script)
            before = stored_bodies(page)
            import_file(page, mutated(lambda doc: doc.__setitem__("bodies", {"v": 1, "owned": ["sony-a6700"], "wish": ["Bad"]})))
            chk("a bodies section with one bad id leaves both lists untouched", stored_bodies(page) == before, stored_bodies(page))
            ctx.close()

            ctx, page = open_phone(browser, {"width": 390, "height": 844}, script)
            import_file(page, mutated(lambda doc: doc.__setitem__("bodies", {"v": 1, "owned": [], "wish": []})))
            chk("an empty bodies section removes the key", stored_bodies(page) in (None, ""), stored_bodies(page))
            ctx.close()

            other = bodies_doc(["canon-r8"], ["nikon-z6"])
            ctx, page = open_phone(browser, {"width": 390, "height": 844}, script)
            import_file(page, mutated(lambda doc: doc.__setitem__("bodies", other)))
            chk("a valid bodies section replaces both lists",
                stored_bodies(page) == json.dumps(other, separators=(",", ":")), stored_bodies(page))
            ctx.close()

            held = (
                "localStorage.setItem('sensorlens.v2', %s);"
                % json.dumps("not-json")
            )
            ctx, page = open_phone(browser, {"width": 390, "height": 844}, held)
            page.locator("#sl2 .sl2-nav [data-tab='corredo']").click()
            page.locator("[data-sheet='backup']").click()
            page.wait_for_selector("[data-act='export-unreadable']")
            chk("the held-store sheet has no Salva file button",
                page.locator("[data-act='save-backup']").count() == 0)
            ctx.close()

            for size, label in (({"width": 390, "height": 844}, "390x844"), ({"width": 360, "height": 640}, "360x640")):
                ctx, page = open_phone(browser, size, seed_script(kit_doc(), extra_doc(), bodies))
                open_backup(page)
                problems = layout_problems(page)
                chk("backup controls fit at " + label, problems == [], problems)
                ctx.close()

            light = dict(kit_doc(), theme="light")
            ctx, page = open_phone(browser, {"width": 390, "height": 844}, seed_script(light, extra_doc(), bodies))
            open_backup(page)
            page.screenshot(path=os.path.join(OUT, "backup-file-light.png"))
            ctx.close()
        finally:
            browser.close()
    print(f"{len(OK)} PASS, {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

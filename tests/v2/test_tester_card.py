#!/usr/bin/env python3
"""2.7.0 tester recruitment card on the classic home and the phone home."""
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.environ.get("URL", "http://127.0.0.1:8765/index.html?mobile=0")
PARTS = urlsplit(RAW)
ORIGIN = "%s://%s" % (PARTS.scheme, PARTS.netloc)
OUT = os.environ.get("OUT", os.path.join(REPO, ".test-output"))
SITE = os.path.join(REPO, "site")
LOGIC = os.path.join(REPO, "src", "v2", "logic.js")
INDEX = os.path.join(SITE, "index.html")
GROUP = "https://groups.google.com/g/sensorlens-tester"
V9O_SHA = "2dcbf483b2d859e85526a241a3b8abbe3365e7ebbb96dda4b2d0a77bec2b9b3a"
TITLE = "Diventa tester dell'app Android"
OK, FAIL = [], []
VIEWPORTS = (
    (1440, 900), (1280, 900), (1100, 900), (1024, 900), (960, 900),
    (900, 900), (899, 900), (768, 900), (768, 600), (640, 900),
    (390, 844), (360, 800), (1920, 900),
)
SL2_BLOCKS = (
    ("<!--sl2-boot-->", "<!--/sl2-boot-->"),
    ("<!--sl2-css-->", "<!--/sl2-css-->"),
    ("<!--sl2-mount-->", "<!--/sl2-mount-->"),
)
TESTER_BLOCKS = (
    ("<!--sl-tester-boot-->", "<!--/sl-tester-boot-->"),
    ("<!--sl-tester-css-->", "<!--/sl-tester-css-->"),
    ("<!--sl-tester-card-->", "<!--/sl-tester-card-->"),
)


def chk(name, cond, info=None):
    (OK if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(info)[:700]))


def strip_blocks(page, pairs):
    for start, end in pairs:
        i = page.index(start)
        j = page.index(end, i) + len(end)
        if page[j:j + 1] == "\n":
            j += 1
        page = page[:i] + page[j:]
    return page


def recover_frozen(page):
    return strip_blocks(page, SL2_BLOCKS + TESTER_BLOCKS)


def parse_rgb(value):
    nums = [float(x) for x in re.findall(r"[\d.]+", value or "")]
    if len(nums) < 3:
        return None
    return nums[0], nums[1], nums[2]


def rel_lum(rgb):
    def chan(c):
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def contrast(fg, bg):
    a, b = rel_lum(fg), rel_lum(bg)
    lighter, darker = max(a, b), min(a, b)
    return (lighter + 0.05) / (darker + 0.05)


def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def wait_http(url, tries=40):
    import urllib.request
    last = None
    for _ in range(tries):
        try:
            urllib.request.urlopen(url, timeout=1).read()
            return
        except Exception as err:
            last = err
            time.sleep(0.1)
    raise RuntimeError("server did not answer: %s" % last)


def rebuild(build_dir):
    env = dict(os.environ)
    env["SENSORLENS_BUILD_DIR"] = build_dir
    return subprocess.run(
        [sys.executable, os.path.join(REPO, "src", "v2", "build_v2.py")],
        env=env, capture_output=True, text=True,
    )


def desktop_geometry(page, width, height):
    return page.evaluate(
        """([width, height]) => {
          const go = document.querySelector('#goCalc');
          const card = document.querySelector('.sl-tester');
          const mast = document.querySelector('.mast');
          const mastTx = document.querySelector('.mast-tx');
          const mastH = document.querySelector('#mastH');
          const band = document.querySelector('.varband');
          const box = (el) => {
            const r = el.getBoundingClientRect();
            return {top: r.top, left: r.left, right: r.right, bottom: r.bottom, width: r.width, height: r.height};
          };
          const inside = (inner, outer) => inner.left >= outer.left - 0.5 && inner.right <= outer.right + 0.5
            && inner.top >= outer.top - 0.5 && inner.bottom <= outer.bottom + 0.5;
          const cardBox = card ? box(card) : null;
          const mastBox = mast ? box(mast) : null;
          const txBox = mastTx ? box(mastTx) : null;
          const titleBox = mastH ? box(mastH) : null;
          const bandBox = band ? box(band) : null;
          return {
            next: !!(go && card && go.nextElementSibling === card),
            width: cardBox ? cardBox.width : null,
            txWidth: txBox ? txBox.width : null,
            inMast: !!(cardBox && mastBox && inside(cardBox, mastBox)),
            gap: (cardBox && bandBox) ? (bandBox.top - cardBox.bottom) : null,
            titleIn: !!(titleBox && mastBox && inside(titleBox, mastBox)),
            overflow: document.documentElement.scrollWidth > width + 1,
            copy: card ? card.innerText : '',
            href: card ? (card.querySelector('.sl-tester-btn') || {}).href : '',
            target: card ? (card.querySelector('.sl-tester-btn') || {}).target : '',
            rel: card ? (card.querySelector('.sl-tester-btn') || {}).rel : '',
            visible: !!(card && cardBox && cardBox.height > 0 && getComputedStyle(card).display !== 'none')
          };
        }""",
        [width, height],
    )


def phone_checks(page, width):
    return page.evaluate(
        """(width) => {
          const start = document.querySelector('section.card.start');
          const card = document.querySelector('.sl2-tester');
          const heading = document.querySelector('.sl2-hrow');
          const main = document.querySelector('.sl2-main');
          const startCard = document.querySelector('section.card.start');
          const btn = card ? card.querySelector('.sl2-tester-btn') : null;
          const title = card ? card.querySelector('b') : null;
          const nav = document.querySelector('#sl2 .sl2-nav');
          const scroller = document.querySelector('#sl2 .sl2-scroll');
          const box = (el) => el.getBoundingClientRect();
          if (card && scroller && nav) {
            const need = Math.max(box(card).bottom, btn ? box(btn).bottom : 0) - box(nav).top + 8;
            if (need > 0) scroller.scrollTop += need;
          }
          const cardBox = card ? box(card) : null;
          const btnBox = btn ? box(btn) : null;
          const titleBox = title ? box(title) : null;
          const navBox = nav ? box(nav) : null;
          const mainBox = main ? box(main) : null;
          const startBox = startCard ? box(startCard) : null;
          const mainStyle = main ? getComputedStyle(main) : null;
          const contentWidth = mainBox && mainStyle
            ? mainBox.width - parseFloat(mainStyle.paddingLeft) - parseFloat(mainStyle.paddingRight)
            : null;
          return {
            order: !!(start && card && heading && start.nextElementSibling === card && card.nextElementSibling === heading),
            heading: heading ? heading.innerText : '',
            cardWidth: cardBox ? cardBox.width : null,
            mainWidth: mainBox ? mainBox.width : null,
            startWidth: startBox ? startBox.width : null,
            contentWidth: contentWidth,
            btnH: btnBox ? btnBox.height : null,
            title: title ? title.textContent : '',
            titleVisible: !!(titleBox && titleBox.height > 0 && titleBox.width > 0),
            aboveNav: !!(cardBox && btnBox && navBox && cardBox.bottom <= navBox.top + 1 && btnBox.bottom <= navBox.top + 1),
            overflow: document.documentElement.scrollWidth > width + 1
              || (scroller && scroller.scrollWidth > scroller.clientWidth + 1)
          };
        }""",
        width,
    )


def main():
    os.makedirs(OUT, exist_ok=True)
    html = open(INDEX, encoding="utf-8").read()
    chk("site/index.html still contains no play.google.com", "play.google.com" not in html)
    frozen = recover_frozen(html)
    chk("rebuild recover: stripping the six marker blocks restores the frozen sha",
        hashlib.sha256(frozen.encode()).hexdigest() == V9O_SHA,
        hashlib.sha256(frozen.encode()).hexdigest())
    build_dir = tempfile.mkdtemp(prefix="sl-tester-rebuild-")
    try:
        open(os.path.join(build_dir, "index.v9o.html"), "w", encoding="utf-8", newline="\n").write(frozen)
        built = rebuild(build_dir)
        reproduced = open(os.path.join(build_dir, "index.v2.html"), "rb").read() if built.returncode == 0 else b""
        chk("rebuild: build_v2.py reproduces site/index.html",
            built.returncode == 0 and reproduced == open(INDEX, "rb").read(),
            built.stderr[-400:])
    finally:
        shutil.rmtree(build_dir, True)

    privacy = open(os.path.join(SITE, "privacy-cookie.html"), encoding="utf-8").read()
    chk("privacy lists the Google Group as a click-only link",
        'href="https://groups.google.com/g/sensorlens-tester"' in privacy
        and "solo se la apri tu" in privacy
        and "groups.google.com" in privacy)
    chk("privacy keeps the 25 November 2026 date",
        "Ultimo aggiornamento: 25 novembre 2026." in privacy)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": width, "height": height})
            page = ctx.new_page()
            page.goto(ORIGIN + "/index.html?mobile=0", wait_until="load", timeout=60000)
            page.wait_for_selector(".sl-tester", timeout=15000)
            page.wait_for_timeout(150)
            geo = desktop_geometry(page, width, height)
            chk("%sx%s classic card follows Vai al Calcolatore" % (width, height), geo.get("next") is True, geo)
            chk("%sx%s classic card width stays within 560px and the mast text" % (width, height),
                geo.get("width") is not None and geo["width"] <= 560.5
                and geo.get("txWidth") is not None and geo["width"] <= geo["txWidth"] + 0.5, geo)
            chk("%sx%s classic card stays inside the hero" % (width, height), geo.get("inMast") is True, geo)
            chk("%sx%s classic card stays at least 8px above the variable band" % (width, height),
                geo.get("gap") is not None and geo["gap"] >= 8, geo)
            chk("%sx%s classic title stays inside the hero" % (width, height), geo.get("titleIn") is True, geo)
            chk("%sx%s classic page has no horizontal overflow" % (width, height), geo.get("overflow") is False, geo)
            chk("%sx%s classic copy and group link" % (width, height),
                TITLE in (geo.get("copy") or "")
                and "Ci servono 12 persone per 14 giorni. È gratis." in (geo.get("copy") or "")
                and geo.get("href") == GROUP
                and geo.get("target") == "_blank"
                and "noopener" in (geo.get("rel") or "")
                and "noreferrer" in (geo.get("rel") or ""), geo)
            ctx.close()

        dark = browser.new_context(viewport={"width": 1440, "height": 900})
        dark.add_init_script("localStorage.setItem('equivFF.theme','dark')")
        page = dark.new_page()
        page.goto(ORIGIN + "/index.html?mobile=0", wait_until="load", timeout=60000)
        page.wait_for_selector(".sl-tester", timeout=15000)
        colors = page.evaluate("""() => {
          const card = document.querySelector('.sl-tester');
          const title = card.querySelector('b');
          const small = card.querySelector('small');
          const cs = getComputedStyle(card);
          return {
            theme: document.documentElement.getAttribute('data-theme'),
            bg: cs.backgroundColor,
            title: getComputedStyle(title).color,
            small: getComputedStyle(small).color
          };
        }""")
        bg = parse_rgb(colors.get("bg"))
        title_c = parse_rgb(colors.get("title"))
        small_c = parse_rgb(colors.get("small"))
        chk("classic dark theme keeps the white tester card",
            colors.get("theme") == "dark" and bg == (255, 255, 255), colors)
        chk("classic dark theme keeps AA contrast on the tester card",
            title_c and small_c and bg
            and contrast(title_c, bg) >= 4.5
            and contrast(small_c, bg) >= 4.5,
            {"title": contrast(title_c, bg) if title_c and bg else None,
             "small": contrast(small_c, bg) if small_c and bg else None})
        dark.close()

        visit = browser.new_context(viewport={"width": 1440, "height": 900})
        page = visit.new_page()
        page.goto(ORIGIN + "/index.html?mobile=0", wait_until="load", timeout=60000)
        page.wait_for_selector(".sl-tester", timeout=15000)
        chk("website visit at 1440 shows the classic tester card",
            page.locator(".sl-tester").is_visible())
        popup = None
        try:
            with page.expect_popup(timeout=8000) as pending:
                page.locator(".sl-tester-btn").click()
            popup = pending.value
            popup.wait_for_load_state("domcontentloaded", timeout=8000)
        except Exception as err:
            chk("the desktop button opens the Google Group in a new tab", False, str(err)[:300])
        else:
            opened = popup.url if popup else ""
            chk("the desktop button opens the Google Group in a new tab",
                opened.startswith(GROUP) or opened.startswith("https://groups.google.com/"),
                opened)
            if popup:
                popup.close()
        visit.close()

        phone_visit = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        page = phone_visit.new_page()
        page.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=60000)
        page.wait_for_selector("#sl2[data-ready='1']", timeout=30000)
        chk("website visit at 390 shows the phone tester card",
            page.locator(".sl2-tester").count() == 1 and page.locator(".sl2-tester").is_visible())
        phone_visit.close()

        for width, height in ((390, 844), (360, 800)):
            for theme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": width, "height": height}, is_mobile=True, has_touch=True)
                if theme == "dark":
                    ctx.add_init_script(
                        "localStorage.setItem('sensorlens.v2', %s);"
                        % json.dumps(json.dumps({"v": 2, "theme": "dark"}))
                    )
                page = ctx.new_page()
                page.goto(ORIGIN + "/index.html?mobile=1", wait_until="load", timeout=60000)
                page.wait_for_selector("#sl2[data-ready='1']", timeout=30000)
                info = phone_checks(page, width)
                label = "%sx%s phone %s" % (width, height, theme)
                chk(label + " card sits between the search card and the preset heading",
                    info.get("order") is True and "Che foto vuoi fare oggi?" in (info.get("heading") or ""), info)
                chk(label + " card width follows the phone main column",
                    info.get("cardWidth") is not None and info.get("startWidth") is not None
                    and info.get("contentWidth") is not None
                    and abs(info["cardWidth"] - info["startWidth"]) <= 1.5
                    and abs(info["cardWidth"] - info["contentWidth"]) <= 1.5, info)
                chk(label + " button is at least 44px tall",
                    info.get("btnH") is not None and info["btnH"] >= 44, info)
                chk(label + " title is fully visible",
                    info.get("title") == TITLE and info.get("titleVisible") is True, info)
                chk(label + " card and button can scroll fully above the tab bar",
                    info.get("aboveNav") is True, info)
                chk(label + " has no horizontal overflow", info.get("overflow") is False, info)
                ctx.close()

        standalone = browser.new_context(
            viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
        )
        page = standalone.new_page()
        cdp = standalone.new_cdp_session(page)
        cdp.send("Emulation.setEmulatedMedia", {"features": [{"name": "display-mode", "value": "standalone"}]})
        page.goto(ORIGIN + "/index.html", wait_until="load", timeout=60000)
        page.wait_for_selector("#sl2[data-ready='1']", timeout=30000)
        stand = page.evaluate("""() => ({
          standalone: matchMedia('(display-mode: standalone)').matches,
          card: !!document.querySelector('.sl2-tester'),
          visible: !!(document.querySelector('.sl2-tester') && document.querySelector('.sl2-tester').getBoundingClientRect().height > 0)
        })""")
        chk("standalone display-mode still shows the phone tester card",
            stand.get("card") is True and stand.get("visible") is True, stand)
        standalone.close()
        browser.close()

    host_port = free_port()
    host_dir = SITE
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(host_port), "--bind", "127.0.0.1", "--directory", host_dir],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        wait_http("http://127.0.0.1:%d/index.html" % host_port)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--host-resolver-rules=MAP appassets.androidplatform.net 127.0.0.1"])
            for query in ("mobile=0", "mobile=1"):
                ctx = browser.new_context(viewport={"width": 390, "height": 844})
                page = ctx.new_page()
                page.goto(
                    "http://appassets.androidplatform.net:%d/index.html?%s" % (host_port, query),
                    wait_until="load", timeout=60000,
                )
                if query == "mobile=1":
                    page.wait_for_selector("#sl2[data-ready='1']", timeout=30000)
                else:
                    page.wait_for_selector("#goCalc", timeout=15000)
                info = page.evaluate("""() => {
                  const desk = document.querySelector('.sl-tester');
                  const style = desk ? getComputedStyle(desk) : null;
                  const box = desk ? desk.getBoundingClientRect() : null;
                  return {
                    app: document.documentElement.classList.contains('sl-android-app'),
                    phoneAbsent: document.querySelector('.sl2-tester') == null,
                    deskHidden: !desk || style.display === 'none' || style.visibility === 'hidden' || !box || box.height === 0
                  };
                }""")
                chk("hostname detector hides the tester card on ?%s" % query,
                    info.get("app") is True and info.get("phoneAbsent") is True and info.get("deskHidden") is True,
                    info)
                ctx.close()
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()

    original_logic = open(LOGIC, "rb").read()
    original_index = open(INDEX, "rb").read()
    try:
        for label, mutated in (
            ("flag false", original_logic.decode("utf-8").replace("var TESTER_CARD = true;", "var TESTER_CARD = false;", 1)),
            ("empty URL", original_logic.decode("utf-8").replace(
                'var TESTER_GROUP_URL = "https://groups.google.com/g/sensorlens-tester";',
                'var TESTER_GROUP_URL = "";',
                1,
            )),
        ):
            open(LOGIC, "w", encoding="utf-8", newline="\n").write(mutated)
            frozen = recover_frozen(open(INDEX, encoding="utf-8").read())
            chk("%s recover keeps the frozen sha" % label,
                hashlib.sha256(frozen.encode()).hexdigest() == V9O_SHA)
            tmp_build = tempfile.mkdtemp(prefix="sl-tester-off-")
            tmp_site = tempfile.mkdtemp(prefix="sl-tester-site-")
            server = None
            try:
                open(os.path.join(tmp_build, "index.v9o.html"), "w", encoding="utf-8", newline="\n").write(frozen)
                built = rebuild(tmp_build)
                page = open(os.path.join(tmp_build, "index.v2.html"), encoding="utf-8").read() if built.returncode == 0 else ""
                chk("%s build has no tester markers and no group href" % label,
                    built.returncode == 0
                    and "sl-tester-" not in page
                    and ('href="%s"' % GROUP) not in page,
                    built.stderr[-300:] if built.returncode else page[page.find("TESTER_CARD"):page.find("TESTER_CARD") + 80])
                shutil.copytree(SITE, os.path.join(tmp_site, "site"))
                shutil.copyfile(os.path.join(tmp_build, "index.v2.html"), os.path.join(tmp_site, "site", "index.html"))
                port = free_port()
                server = subprocess.Popen(
                    [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1",
                     "--directory", os.path.join(tmp_site, "site")],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                wait_http("http://127.0.0.1:%d/index.html" % port)
                with sync_playwright() as pw:
                    browser = pw.chromium.launch()
                    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
                    pg = ctx.new_page()
                    pg.goto("http://127.0.0.1:%d/index.html?mobile=1" % port, wait_until="load", timeout=60000)
                    pg.wait_for_selector("#sl2[data-ready='1']", timeout=30000)
                    chk("%s phone home has no tester card" % label, pg.locator(".sl2-tester").count() == 0)
                    browser.close()
            finally:
                if server:
                    server.terminate()
                    try:
                        server.wait(timeout=5)
                    except Exception:
                        server.kill()
                shutil.rmtree(tmp_build, True)
                shutil.rmtree(tmp_site, True)
                open(LOGIC, "wb").write(original_logic)
    finally:
        open(LOGIC, "wb").write(original_logic)
        frozen = recover_frozen(original_index.decode("utf-8"))
        restore_dir = tempfile.mkdtemp(prefix="sl-tester-restore-")
        try:
            open(os.path.join(restore_dir, "index.v9o.html"), "w", encoding="utf-8", newline="\n").write(frozen)
            built = rebuild(restore_dir)
            if built.returncode == 0:
                shutil.copyfile(os.path.join(restore_dir, "index.v2.html"), INDEX)
            chk("shipped logic.js stays on and the rebuilt page matches",
                b'var TESTER_CARD = true;' in open(LOGIC, "rb").read()
                and b'var TESTER_GROUP_URL = "https://groups.google.com/g/sensorlens-tester";' in open(LOGIC, "rb").read()
                and built.returncode == 0
                and open(INDEX, "rb").read() == original_index,
                built.stderr[-300:])
        finally:
            shutil.rmtree(restore_dir, True)
            if os.environ.get("SENSORLENS_BUILD_DIR"):
                os.environ.pop("SENSORLENS_BUILD_DIR", None)

    print("%d PASS, %d FAIL" % (len(OK), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
